
import { network } from "hardhat";

async function main() {
    const { viem } = await network.connect();

    console.log("Deploying CredentialRegistry...");

    const registry = await viem.deployContract("CredentialRegistry");

    console.log("Deployment successful!");
    console.log("Contract address:", registry.address);
}

main().catch((error) => {
    console.error("Deployment failed:", error);
    process.exitCode = 1;
});
