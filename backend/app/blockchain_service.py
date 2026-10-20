
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from eth_account import Account
from web3 import Web3
from web3.exceptions import ContractLogicError, TimeExhausted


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

