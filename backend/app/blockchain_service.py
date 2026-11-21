
import json
import logging
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from eth_account import Account
from web3 import Web3
from web3.exceptions import ContractLogicError, TimeExhausted

logger = logging.getLogger("blockintel.blockchain_service")


# --------------------------------------------------
# Configuration
# --------------------------------------------------

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"

ABI_PATH = (
    BACKEND_DIR
    / "blockchain"
    / "artifacts"
    / "contracts"
    / "CredentialRegistry.sol"
    / "CredentialRegistry.json"
)

load_dotenv(ENV_PATH)

# Some hosted RPC plans (including some Alchemy keys) reject eth_getLogs.
# A public Sepolia RPC is used as a fallback for event scanning only.
DEFAULT_LOGS_RPC_URL = "https://ethereum-sepolia-rpc.publicnode.com"
LOG_CHUNK_SIZE = 45_000  # Public providers usually cap eth_getLogs ranges.

CONTRACT_EVENTS = {
    "CredentialRegistered": "CredentialRegistered(bytes32,address)",
    "CredentialRevoked": "CredentialRevoked(bytes32,address)",
    "IssuerAuthorized": "IssuerAuthorized(address)",
    "IssuerRemoved": "IssuerRemoved(address)",
}


# --------------------------------------------------
# Blockchain Service
# --------------------------------------------------

class BlockchainService:

    def __init__(self):
        rpc_url = os.getenv("SEPOLIA_RPC_URL")
        private_key = os.getenv("SEPOLIA_PRIVATE_KEY")
        contract_address = os.getenv("CREDENTIAL_REGISTRY_ADDRESS")

        if not rpc_url:
            raise RuntimeError("SEPOLIA_RPC_URL is missing from backend/.env")

        if not private_key:
            raise RuntimeError(
                "SEPOLIA_PRIVATE_KEY is missing from backend/.env"
            )

        if not contract_address:
            raise RuntimeError(
                "CREDENTIAL_REGISTRY_ADDRESS is missing from backend/.env"
            )

        if not ABI_PATH.exists():
            raise FileNotFoundError(
                f"Contract artifact not found: {ABI_PATH}"
            )

        self.w3 = Web3(Web3.HTTPProvider(rpc_url))

        if not self.w3.is_connected():
            raise ConnectionError("Could not connect to the Sepolia RPC")

        self.account = Account.from_key(private_key)

        with open(ABI_PATH, "r", encoding="utf-8") as file:
            artifact = json.load(file)

        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(contract_address),
            abi=artifact["abi"],
        )

        # Confirm that the configured address contains deployed bytecode.
        code = self.w3.eth.get_code(self.contract.address)

        if not code:
            raise RuntimeError(
                "No contract bytecode found at CREDENTIAL_REGISTRY_ADDRESS "
                "on the configured network"
            )

        # Separate clients for event scanning. eth_getLogs is often blocked on
        # managed RPC plans, so try the configured logs RPC, a public RPC, then
        # the main RPC as a last resort.
        logs_urls: List[str] = []
        configured_logs_url = os.getenv("SEPOLIA_LOGS_RPC_URL")
        if configured_logs_url:
            logs_urls.append(configured_logs_url)
        if DEFAULT_LOGS_RPC_URL not in logs_urls:
            logs_urls.append(DEFAULT_LOGS_RPC_URL)
        if rpc_url not in logs_urls:
            logs_urls.append(rpc_url)
        self.logs_clients = [
            Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 30}))
            for url in logs_urls
        ]

        self._deploy_block: Optional[int] = None
        if os.getenv("SEPOLIA_DEPLOY_BLOCK"):
            try:
                self._deploy_block = int(os.getenv("SEPOLIA_DEPLOY_BLOCK", ""))
            except ValueError:
                logger.warning("Invalid SEPOLIA_DEPLOY_BLOCK value; will detect it automatically")
        self._block_timestamps: Dict[int, str] = {}

    # --------------------------------------------------
    # Helpers
    # --------------------------------------------------

    @staticmethod
    def _normalize_hash(sha256_hash: str) -> bytes:
        """Convert a 64-character SHA-256 hex digest to bytes32."""

        if not isinstance(sha256_hash, str):
            raise ValueError("SHA-256 hash must be a string")

        normalized = sha256_hash.strip()

        if normalized.startswith(("0x", "0X")):
            normalized = normalized[2:]

        if len(normalized) != 64:
            raise ValueError(
                "SHA-256 hash must contain exactly 64 hexadecimal characters"
            )

        try:
            hash_bytes = bytes.fromhex(normalized)
        except ValueError as exc:
            raise ValueError(
                "SHA-256 hash contains invalid hexadecimal characters"
            ) from exc

        if hash_bytes == bytes(32):
            raise ValueError("An empty hash cannot be used")

        return hash_bytes

    def _check_issuer_authorization(self) -> None:
        """Fail early if this wallet cannot register credentials."""

        is_authorized = self.contract.functions.authorizedIssuers(
            self.account.address
        ).call()

        if not is_authorized:
            owner = self.contract.functions.owner().call()

            raise RuntimeError(
                "Backend wallet is not an authorized issuer. "
                f"Backend wallet: {self.account.address}. "
                f"Contract owner: {owner}. "
                "The contract owner must authorize the backend wallet "
                "before it can register credentials."
            )

    # --------------------------------------------------
    # Connection status
    # --------------------------------------------------

    def connection_status(self) -> dict:
        return {
            "connected": self.w3.is_connected(),
            "network": "Sepolia",
            "chain_id": self.w3.eth.chain_id,
            "wallet_address": self.account.address,
            "contract_address": self.contract.address,
            "wallet_is_authorized_issuer": (
                self.contract.functions.authorizedIssuers(
                    self.account.address
                ).call()
            ),
            "contract_owner": self.contract.functions.owner().call(),
        }

    # --------------------------------------------------
    # On-chain history (event scanning)
    # --------------------------------------------------

    def _deploy_block_number(self) -> int:
        """Find the block in which the configured contract was deployed."""
        if self._deploy_block is not None:
            return self._deploy_block

        try:
            low, high = 0, self.w3.eth.block_number
            while low < high:
                middle = (low + high) // 2
                if self.w3.eth.get_code(self.contract.address, middle):
                    high = middle
                else:
                    low = middle + 1
            self._deploy_block = low
        except Exception as exc:
            logger.warning(
                "Could not detect contract deployment block, scanning from 0: %s", exc
            )
            self._deploy_block = 0

        return self._deploy_block

    def _block_timestamp(self, block_number: int) -> str:
        """Return an ISO-8601 timestamp for a block (cached per service instance)."""
        if block_number not in self._block_timestamps:
            try:
                timestamp = self.w3.eth.get_block(block_number)["timestamp"]
                self._block_timestamps[block_number] = datetime.fromtimestamp(
                    timestamp, tz=timezone.utc
                ).isoformat()
            except Exception as exc:
                logger.warning("Could not read timestamp for block %s: %s", block_number, exc)
                self._block_timestamps[block_number] = ""
        return self._block_timestamps[block_number]

    def _get_contract_logs(self, from_block: int, to_block: int) -> List[Dict[str, Any]]:
        """Fetch all logs emitted by the contract, trying multiple RPC providers."""
        topic_signatures = [
            Web3.to_hex(Web3.keccak(text=signature))
            for signature in CONTRACT_EVENTS.values()
        ]
        last_error: Optional[Exception] = None

        for client in self.logs_clients:
            try:
                collected: List[Dict[str, Any]] = []
                start = from_block
                while start <= to_block:
                    end = min(start + LOG_CHUNK_SIZE - 1, to_block)
                    collected.extend(
                        client.eth.get_logs(
                            {
                                "address": self.contract.address,
                                "fromBlock": start,
                                "toBlock": end,
                                "topics": [topic_signatures],
                            }
                        )
                    )
                    start = end + 1
                return collected
            except Exception as exc:
                last_error = exc
                logger.warning("Event scan failed on one RPC provider: %s", exc)

        raise RuntimeError(
            f"Unable to read Sepolia event logs: {last_error}"
        ) from last_error

    @staticmethod
    def _hash_hex(value: Any) -> str:
        """Normalize a bytes32 event argument to a 64-char hex string."""
        text = value.hex() if hasattr(value, "hex") else str(value)
        return text.removeprefix("0x").lower()

    def get_onchain_history(
        self,
        page: int = 1,
        limit: int = 10,
        query: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Rebuild credential history from CredentialRegistry events on Sepolia.

        Unlike /api/credentials/history, this does not depend on MongoDB.
        Only data that actually exists on-chain (hash, issuer, tx, timestamps,
        revocation state) is returned; filenames and IPFS CIDs are not stored
        on-chain and will therefore be missing.
        """
        from_block = self._deploy_block_number()
        to_block = self.w3.eth.block_number
        logs = self._get_contract_logs(from_block, to_block)

        processors = {
            name: getattr(self.contract.events, name)()
            for name in CONTRACT_EVENTS
        }
        topic_to_name = {
            Web3.to_hex(Web3.keccak(text=signature)).lower(): name
            for name, signature in CONTRACT_EVENTS.items()
        }

        credentials: Dict[str, Dict[str, Any]] = {}
        issuer_activity: List[Dict[str, Any]] = []

        for log in logs:
            topics = log.get("topics", [])
            if not topics:
                continue
            event_name = topic_to_name.get(Web3.to_hex(topics[0]).lower())
            if not event_name:
                continue

            try:
                decoded = processors[event_name].process_log(log)
                args = decoded["args"]
            except Exception as exc:
                logger.warning("Could not decode %s event: %s", event_name, exc)
                continue

            tx_hash = Web3.to_hex(log["transactionHash"]).removeprefix("0x")
            block_number = int(log["blockNumber"])
            registered_at = self._block_timestamp(block_number)

            if event_name == "CredentialRegistered":
                credential_hash = self._hash_hex(args["credentialHash"])
                issuer = Web3.to_checksum_address(args["issuer"])
                credentials[credential_hash] = {
                    "id": f"register-{tx_hash}",
                    "credential_hash": credential_hash,
                    "filename": "On-chain credential (hash only)",
                    "issuer_user_id": "",
                    "issuer_name": f"On-chain issuer {issuer[:10]}...",
                    "network": "Sepolia",
                    "chain_id": self.w3.eth.chain_id,
                    "contract_address": self.contract.address,
                    "registration_tx_hash": tx_hash,
                    "registered_at": registered_at,
                    "revocation_tx_hash": None,
                    "revoked_at": None,
                    "revoked_by_user_id": None,
                    "is_revoked": False,
                    "registered": True,
                    "valid": True,
                    "issuer": issuer,
                    "registration_block": block_number,
                    "metadata": {"source": "sepolia_events"},
                }
            elif event_name == "CredentialRevoked":
                credential_hash = self._hash_hex(args["credentialHash"])
                revoked_by = Web3.to_checksum_address(args["issuer"])
                item = credentials.get(credential_hash)
                if item is None:
                    item = {
                        "id": f"revoke-{tx_hash}",
                        "credential_hash": credential_hash,
                        "filename": "On-chain credential (hash only)",
                        "issuer_user_id": "",
                        "issuer_name": f"On-chain issuer {revoked_by[:10]}...",
                        "network": "Sepolia",
                        "chain_id": self.w3.eth.chain_id,
                        "contract_address": self.contract.address,
                        "registration_tx_hash": tx_hash,
                        "registered_at": registered_at,
                        "metadata": {"source": "sepolia_events"},
                    }
                    credentials[credential_hash] = item
                item.update(
                    {
                        "is_revoked": True,
                        "revoked": True,
                        "revocation_tx_hash": tx_hash,
                        "revoked_at": registered_at,
                        "revoked_by_user_id": revoked_by,
                    }
                )
            elif event_name in {"IssuerAuthorized", "IssuerRemoved"}:
                address = Web3.to_checksum_address(args["issuer"])
                issuer_activity.append(
                    {
                        "event": event_name,
                        "address": address,
                        "transaction_hash": tx_hash,
                        "block_number": block_number,
                        "timestamp": registered_at,
                    }
                )

        items = sorted(
            credentials.values(),
            key=lambda entry: entry.get("registration_block", 0),
            reverse=True,
        )

        # Refresh status from the contract so the result is never stale.
        for item in items:
            try:
                status = self.get_credential_status(item["credential_hash"])
                item["registered"] = status["registered"]
                item["revoked"] = status["revoked"]
                item["valid"] = status["valid"]
                item["is_revoked"] = status["revoked"]
                if status.get("issuer"):
                    item["issuer"] = status["issuer"]
            except Exception as exc:
                logger.warning(
                    "Could not refresh on-chain status for %s: %s",
                    item["credential_hash"],
                    exc,
                )

        issuer_activity.sort(key=lambda entry: entry["block_number"], reverse=True)

        if query and query.strip():
            needle = query.strip().lower()
            items = [
                item
                for item in items
                if any(
                    needle in str(item.get(field) or "").lower()
                    for field in (
                        "credential_hash",
                        "registration_tx_hash",
                        "revocation_tx_hash",
                        "issuer",
                        "issuer_name",
                        "filename",
                    )
                )
            ]

        total = len(items)
        safe_limit = max(1, limit)
        start = (max(1, page) - 1) * safe_limit
        paged_items = items[start : start + safe_limit]

        return {
            "items": paged_items,
            "total": total,
            "page": max(1, page),
            "limit": safe_limit,
            "pages": max(1, math.ceil(total / safe_limit)),
            "network": "Sepolia",
            "chain_id": self.w3.eth.chain_id,
            "contract_address": self.contract.address,
            "from_block": from_block,
            "to_block": to_block,
            "issuer_activity": issuer_activity,
        }

    # --------------------------------------------------
    # Credential verification
    # --------------------------------------------------

    def verify_credential(self, sha256_hash: str) -> bool:
        """
        Return True only if the credential is registered
        and has not been revoked.
        """

        hash_bytes = self._normalize_hash(sha256_hash)

        return self.contract.functions.verifyCredential(
            hash_bytes
        ).call()

    # --------------------------------------------------
    # Credential registration
    # --------------------------------------------------

    def register_credential(self, sha256_hash: str) -> str:
        """Register a credential hash and return its transaction hash."""

        hash_bytes = self._normalize_hash(sha256_hash)

        # Check issuer authorization before attempting a transaction.
        self._check_issuer_authorization()

        # Avoid duplicate registration.
        is_registered = self.contract.functions.isRegistered(
            hash_bytes
        ).call()

        if is_registered:
            raise ValueError(
                "This credential hash is already registered. "
                "Use the verification endpoint to check its status."
            )

        # Simulate the contract call to catch reverts before sending.
        try:
            self.contract.functions.registerCredential(
                hash_bytes
            ).call({"from": self.account.address})
        except ContractLogicError as exc:
            raise RuntimeError(
                f"Contract rejected credential registration: {exc}"
            ) from exc

        # Build and sign the transaction.
        nonce = self.w3.eth.get_transaction_count(
            self.account.address,
            "pending",
        )

        register_call = self.contract.functions.registerCredential(hash_bytes)

        # Estimate the gas needed for this specific transaction.
        estimated_gas = register_call.estimate_gas({
            "from": self.account.address,
        })

        # Add a 30% safety margin.
        gas_limit = (estimated_gas * 130) // 100

        transaction = register_call.build_transaction({
            "from": self.account.address,
            "nonce": nonce,
            "chainId": self.w3.eth.chain_id,
            "gas": gas_limit,
            "gasPrice": self.w3.eth.gas_price,
        })

        signed_tx = self.account.sign_transaction(transaction)

        tx_hash = self.w3.eth.send_raw_transaction(
            signed_tx.raw_transaction
        )

        # Wait for confirmation.
        try:
            receipt = self.w3.eth.wait_for_transaction_receipt(
                tx_hash,
                timeout=180,
            )
        except TimeExhausted as exc:
            raise RuntimeError(
                "Transaction was submitted but confirmation timed out. "
                f"Transaction hash: {tx_hash.hex()}. "
                "Check Sepolia Etherscan before retrying."
            ) from exc

        if receipt.status != 1:
            raise RuntimeError(
                "Credential registration transaction reverted. "
                f"Transaction hash: {tx_hash.hex()}. "
                f"Block number: {receipt.blockNumber}. "
                "Check the transaction on Sepolia Etherscan."
            )

        return tx_hash.hex()

    # --------------------------------------------------
    # Detailed status & Revocation
    # --------------------------------------------------

    def is_registered(self, sha256_hash: str) -> bool:
        """Return True if credential hash is registered on-chain."""
        hash_bytes = self._normalize_hash(sha256_hash)
        return self.contract.functions.isRegistered(hash_bytes).call()

    def is_revoked(self, sha256_hash: str) -> bool:
        """Return True if credential hash is marked revoked on-chain."""
        hash_bytes = self._normalize_hash(sha256_hash)
        return self.contract.functions.isRevoked(hash_bytes).call()

    def get_credential_status(self, sha256_hash: str) -> dict:
        """
        Query smart contract for complete registration, revocation,
        and issuer details.
        """
        hash_bytes = self._normalize_hash(sha256_hash)
        is_reg = self.contract.functions.isRegistered(hash_bytes).call()
        is_rev = self.contract.functions.isRevoked(hash_bytes).call() if is_reg else False
        issuer = self.contract.functions.credentialIssuer(hash_bytes).call() if is_reg else None
        is_valid = is_reg and not is_rev

        return {
            "sha256_hash": sha256_hash,
            "registered": bool(is_reg),
            "revoked": bool(is_rev),
            "valid": bool(is_valid),
            "issuer": issuer,
        }

    def revoke_credential(self, sha256_hash: str) -> str:
        """Revoke a previously registered credential on the blockchain."""
        hash_bytes = self._normalize_hash(sha256_hash)

        # 1. Check that backend wallet is authorized
        self._check_issuer_authorization()

        # 2. Check registration status
        is_registered = self.contract.functions.isRegistered(hash_bytes).call()
        if not is_registered:
            raise ValueError(
                "This credential hash is not registered on the blockchain and cannot be revoked."
            )

        # 3. Check revocation status
        is_revoked = self.contract.functions.isRevoked(hash_bytes).call()
        if is_revoked:
            raise ValueError(
                "This credential hash is already revoked on the blockchain."
            )

        # 4. Check issuer permission
        owner = self.contract.functions.owner().call()
        original_issuer = self.contract.functions.credentialIssuer(hash_bytes).call()
        if (
            self.account.address.lower() != owner.lower()
            and self.account.address.lower() != original_issuer.lower()
        ):
            raise RuntimeError(
                f"Backend wallet {self.account.address} is not permitted to revoke this credential. "
                f"Original issuer: {original_issuer}, Owner: {owner}."
            )

        # 5. Pre-flight simulation
        try:
            self.contract.functions.revokeCredential(hash_bytes).call(
                {"from": self.account.address}
            )
        except ContractLogicError as exc:
            raise RuntimeError(
                f"Contract rejected credential revocation: {exc}"
            ) from exc

        # 6. Build and sign transaction
        nonce = self.w3.eth.get_transaction_count(
            self.account.address,
            "pending",
        )

        revoke_call = self.contract.functions.revokeCredential(hash_bytes)

        estimated_gas = revoke_call.estimate_gas({
            "from": self.account.address,
        })
        gas_limit = (estimated_gas * 130) // 100

        transaction = revoke_call.build_transaction({
            "from": self.account.address,
            "nonce": nonce,
            "chainId": self.w3.eth.chain_id,
            "gas": gas_limit,
            "gasPrice": self.w3.eth.gas_price,
        })

        signed_tx = self.account.sign_transaction(transaction)
        tx_hash = self.w3.eth.send_raw_transaction(
            signed_tx.raw_transaction
        )

        # 7. Wait for receipt confirmation
        try:
            receipt = self.w3.eth.wait_for_transaction_receipt(
                tx_hash,
                timeout=180,
            )
        except TimeExhausted as exc:
            raise RuntimeError(
                "Revocation transaction was submitted but confirmation timed out. "
                f"Transaction hash: {tx_hash.hex()}. "
                "Check Sepolia Etherscan before retrying."
            ) from exc

        if receipt.status != 1:
            raise RuntimeError(
                "Credential revocation transaction reverted. "
                f"Transaction hash: {tx_hash.hex()}. "
                f"Block number: {receipt.blockNumber}. "
                "Check the transaction on Sepolia Etherscan."
            )

        return tx_hash.hex()

