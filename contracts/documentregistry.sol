// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract DocumentRegistry {
    // We store the hash and the time it was "notarized"
    mapping(bytes32 => uint256) public docs;

    event DocumentStored(bytes32 indexed docHash, uint256 timestamp);

    function storeDocument(bytes32 _hash) public {
        require(docs[_hash] == 0, "This document fingerprint is already on the blockchain!");
        docs[_hash] = block.timestamp;
        emit DocumentStored(_hash, block.timestamp);
    }

    function verifyDocument(bytes32 _hash) public view returns (bool, uint256) {
        return (docs[_hash] > 0, docs[_hash]);
    }
}