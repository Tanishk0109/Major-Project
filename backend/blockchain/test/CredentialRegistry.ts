
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { network } from "hardhat";

describe("CredentialRegistry", async function () {
    const { viem } = await network.create();

    it("should authorize the deployer as the initial issuer", async function () {
        const registry = await viem.deployContract("CredentialRegistry");
        const [deployer] = await viem.getWalletClients();

        assert.equal(
            await registry.read.authorizedIssuers([deployer.account.address]),
            true,
        );
    });

    it("should register and verify a credential", async function () {
        const registry = await viem.deployContract("CredentialRegistry");
        const hash = `0x${"a".repeat(64)}` as `0x${string}`;

        await registry.write.registerCredential([hash]);

        assert.equal(await registry.read.isRegistered([hash]), true);
        assert.equal(await registry.read.verifyCredential([hash]), true);
    });

    it("should reject duplicate credential registration", async function () {
        const registry = await viem.deployContract("CredentialRegistry");
        const hash = `0x${"b".repeat(64)}` as `0x${string}`;

        await registry.write.registerCredential([hash]);

        await assert.rejects(
            registry.write.registerCredential([hash]),
        );
    });

    it("should reject registration of an empty hash", async function () {
        const registry = await viem.deployContract("CredentialRegistry");
        const emptyHash = `0x${"0".repeat(64)}` as `0x${string}`;

        await assert.rejects(
            registry.write.registerCredential([emptyHash]),
        );
    });

    it("should reject registration by an unauthorized account", async function () {
        const registry = await viem.deployContract("CredentialRegistry");
        const walletClients = await viem.getWalletClients();
        const unauthorized = walletClients[1];

        assert.ok(unauthorized, "Expected a second test account");

        const hash = `0x${"c".repeat(64)}` as `0x${string}`;

        await assert.rejects(
            registry.write.registerCredential([hash], {
                account: unauthorized.account,
            }),
        );
    });

    it("should revoke a credential and make it unverifiable", async function () {
        const registry = await viem.deployContract("CredentialRegistry");
        const hash = `0x${"d".repeat(64)}` as `0x${string}`;

        await registry.write.registerCredential([hash]);
        await registry.write.revokeCredential([hash]);

        assert.equal(await registry.read.isRegistered([hash]), true);
        assert.equal(await registry.read.isRevoked([hash]), true);
        assert.equal(await registry.read.verifyCredential([hash]), false);
    });

    it("should allow the owner to authorize another issuer", async function () {
        const registry = await viem.deployContract("CredentialRegistry");
        const walletClients = await viem.getWalletClients();
        const secondWallet = walletClients[1];

        assert.ok(secondWallet, "Expected a second test account");

        await registry.write.authorizeIssuer([
            secondWallet.account.address,
        ]);

        assert.equal(
            await registry.read.authorizedIssuers([
                secondWallet.account.address,
            ]),
            true,
        );
    });
});
