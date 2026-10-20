
from app.blockchain_service import BlockchainService

service = BlockchainService()

tx_hash = (
    "3ee7bc2fe25b298010d7f6b463e6794928681aca98293a37b92b38f7f8afde48"
)

credential_hash = bytes.fromhex(
    "72ef5c227781aa893649e98723f40e2dcedc3812c3607f1a5b360110d6293576"
)

contract = service.contract
w3 = service.w3

print("Connected:", w3.is_connected())
print("Chain ID:", w3.eth.chain_id)
print("Contract:", contract.address)
print("Backend wallet:", service.account.address)

owner = contract.functions.owner().call()
authorized = contract.functions.authorizedIssuers(
    service.account.address
).call()

print("Contract owner:", owner)
print("Backend wallet authorized:", authorized)
print("Hash registered:", contract.functions.isRegistered(
    credential_hash
).call())
print("Hash revoked:", contract.functions.isRevoked(
    credential_hash
).call())

receipt = w3.eth.get_transaction_receipt(tx_hash)

print("Transaction status:", receipt.status)
print("Gas used:", receipt.gasUsed)
print("Gas limit:", w3.eth.get_transaction(tx_hash)["gas"])
print("Block number:", receipt.blockNumber)
print("Transaction sender:", w3.eth.get_transaction(tx_hash)["from"])
print("Transaction destination:", w3.eth.get_transaction(tx_hash)["to"])
