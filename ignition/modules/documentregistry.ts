import { buildModule } from "@nomicfoundation/hardhat-ignition/modules";

const DocumentRegistryModule = buildModule("DocumentRegistryModule", (m) => {
  // Tell the Ignition engine to deploy our specific contract
  const registry = m.contract("DocumentRegistry");

  return { registry };
});

export default DocumentRegistryModule;