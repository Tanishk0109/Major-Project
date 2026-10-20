
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

contract CredentialRegistry {
    address public owner;

    mapping(address => bool) public authorizedIssuers;
    mapping(bytes32 => bool) private registeredHashes;
    mapping(bytes32 => bool) private revokedHashes;
    mapping(bytes32 => address) public credentialIssuer;

    event IssuerAuthorized(address indexed issuer);
    event IssuerRemoved(address indexed issuer);

    event CredentialRegistered(
        bytes32 indexed credentialHash,
        address indexed issuer
    );

    event CredentialRevoked(
        bytes32 indexed credentialHash,
        address indexed issuer
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier onlyIssuer() {
        require(authorizedIssuers[msg.sender], "Not authorized issuer");
        _;
    }

    constructor() {
        owner = msg.sender;
        authorizedIssuers[msg.sender] = true;
        emit IssuerAuthorized(msg.sender);
    }

    function authorizeIssuer(address issuer) external onlyOwner {
        require(issuer != address(0), "Invalid issuer");
        authorizedIssuers[issuer] = true;
        emit IssuerAuthorized(issuer);
    }

    function removeIssuer(address issuer) external onlyOwner {
        authorizedIssuers[issuer] = false;
        emit IssuerRemoved(issuer);
    }

    function registerCredential(
        bytes32 credentialHash
    ) external onlyIssuer {
        require(credentialHash != bytes32(0), "Empty hash");
        require(!registeredHashes[credentialHash], "Already registered");

        registeredHashes[credentialHash] = true;
        credentialIssuer[credentialHash] = msg.sender;

        emit CredentialRegistered(credentialHash, msg.sender);
    }

    function verifyCredential(
        bytes32 credentialHash
    ) external view returns (bool) {
        return registeredHashes[credentialHash]
            && !revokedHashes[credentialHash];
    }

    function isRegistered(
        bytes32 credentialHash
    ) external view returns (bool) {
        return registeredHashes[credentialHash];
    }

    function isRevoked(
        bytes32 credentialHash
    ) external view returns (bool) {
        return revokedHashes[credentialHash];
    }

    function revokeCredential(
        bytes32 credentialHash
    ) external {
        require(
            authorizedIssuers[msg.sender],
            "Not authorized issuer"
        );
        require(registeredHashes[credentialHash], "Not registered");
        require(!revokedHashes[credentialHash], "Already revoked");
        require(
            credentialIssuer[credentialHash] == msg.sender
                || msg.sender == owner,
            "Not credential issuer"
        );

        revokedHashes[credentialHash] = true;
        emit CredentialRevoked(credentialHash, msg.sender);
    }
}
