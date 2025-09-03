#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FastMCP Sepolia Ethereum MCP Server

A Model Context Protocol (MCP) server for interacting with the Sepolia Ethereum testnet.
This server provides debugging tools and blockchain interaction capabilities through the MCP protocol.

Features:
- get_tx: Fetch raw transaction by hash
- get_receipt: Fetch transaction receipt and status by hash
- verify_tx: Verify transaction inclusion and confirmations
- get_logs: Query logs by address/topics and block range
- decode_logs: Decode logs using a provided contract ABI
- current_block: Get current chain head block number
"""

import os
import sys
from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from web3 import Web3
from eth_abi import decode
import json

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Get RPC URL from environment
SEPOLIA_RPC_URL = os.getenv("SEPOLIA_RPC_URL")
if not SEPOLIA_RPC_URL:
    print("Error: SEPOLIA_RPC_URL environment variable not set!", file=sys.stderr)
    print("Please set it to your Sepolia RPC endpoint (e.g., Infura, Alchemy)", file=sys.stderr)
    sys.exit(1)

# Initialize Web3 connection
w3 = Web3(Web3.HTTPProvider(SEPOLIA_RPC_URL))

# Create FastMCP server
mcp = FastMCP("Sepolia Ethereum MCP Server")


@mcp.tool()
def get_tx(tx_hash: str) -> Dict[str, Any]:
    """Fetch raw transaction by hash"""
    try:
        tx = w3.eth.get_transaction(tx_hash)
        return {
            "hash": tx.hash.hex(),
            "from": tx['from'],
            "to": tx['to'],
            "value": str(tx['value']),
            "gas": tx['gas'],
            "gasPrice": str(tx['gasPrice']),
            "nonce": tx['nonce'],
            "data": tx['input'].hex(),
            "blockNumber": tx['blockNumber'],
            "blockHash": tx['blockHash'].hex() if tx['blockHash'] else None,
            "transactionIndex": tx['transactionIndex']
        }
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def get_receipt(tx_hash: str) -> Dict[str, Any]:
    """Fetch transaction receipt and status by hash"""
    try:
        receipt = w3.eth.get_transaction_receipt(tx_hash)
        return {
            "transactionHash": receipt['transactionHash'].hex(),
            "blockNumber": receipt['blockNumber'],
            "blockHash": receipt['blockHash'].hex(),
            "transactionIndex": receipt['transactionIndex'],
            "from": receipt['from'],
            "to": receipt['to'],
            "gasUsed": receipt['gasUsed'],
            "effectiveGasPrice": str(receipt['effectiveGasPrice']),
            "status": receipt['status'],
            "logs": [
                {
                    "address": log['address'],
                    "topics": [topic.hex() for topic in log['topics']],
                    "data": log['data'].hex()
                }
                for log in receipt['logs']
            ]
        }
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def verify_tx(tx_hash: str) -> Dict[str, Any]:
    """Verify transaction inclusion and confirmations"""
    try:
        # Get transaction and receipt
        tx = w3.eth.get_transaction(tx_hash)
        receipt = w3.eth.get_transaction_receipt(tx_hash)
        
        # Get current block number
        current_block = w3.eth.block_number
        
        # Calculate confirmations
        confirmations = current_block - receipt['blockNumber'] + 1 if receipt['blockNumber'] else 0
        
        return {
            "transactionHash": tx_hash,
            "included": receipt['blockNumber'] is not None,
            "blockNumber": receipt['blockNumber'],
            "confirmations": confirmations,
            "status": receipt['status'],
            "success": receipt['status'] == 1
        }
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def get_logs(
    address: Optional[str] = None,
    topics: Optional[List[str]] = None,
    from_block: Optional[int] = None,
    to_block: Optional[int] = None
) -> Dict[str, Any]:
    """Query logs by address/topics and block range"""
    try:
        # Set default block range if not provided
        if from_block is None:
            from_block = w3.eth.block_number - 1000  # Last 1000 blocks
        if to_block is None:
            to_block = "latest"
        
        # Prepare filter parameters
        filter_params = {
            "fromBlock": from_block,
            "toBlock": to_block
        }
        
        if address:
            filter_params["address"] = address
        
        if topics:
            filter_params["topics"] = topics
        
        # Get logs
        logs = w3.eth.get_logs(filter_params)
        
        return {
            "logs": [
                {
                    "address": log['address'],
                    "topics": [topic.hex() for topic in log['topics']],
                    "data": log['data'].hex(),
                    "blockNumber": log['blockNumber'],
                    "transactionHash": log['transactionHash'].hex(),
                    "logIndex": log['logIndex']
                }
                for log in logs
            ],
            "count": len(logs)
        }
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def decode_logs(logs: List[Dict[str, Any]], abi: str) -> Dict[str, Any]:
    """Decode logs using a provided contract ABI"""
    try:
        # Parse ABI
        contract_abi = json.loads(abi)
        
        # Create contract instance for decoding
        contract = w3.eth.contract(abi=contract_abi)
        
        decoded_logs = []
        for log in logs:
            try:
                # Decode the log
                decoded = contract.events.processLog(log)
                decoded_logs.append({
                    "event": decoded['event'],
                    "args": dict(decoded['args']),
                    "address": log['address'],
                    "blockNumber": log['blockNumber'],
                    "transactionHash": log['transactionHash']
                })
            except Exception as e:
                decoded_logs.append({
                    "error": f"Failed to decode log: {str(e)}",
                    "raw_log": log
                })
        
        return {
            "decoded_logs": decoded_logs,
            "successful_decodes": len([log for log in decoded_logs if "error" not in log])
        }
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def current_block() -> Dict[str, Any]:
    """Get current chain head block number"""
    try:
        block_number = w3.eth.block_number
        block = w3.eth.get_block(block_number)
        
        return {
            "blockNumber": block_number,
            "blockHash": block['hash'].hex(),
            "timestamp": block['timestamp'],
            "gasLimit": block['gasLimit'],
            "gasUsed": block['gasUsed'],
            "transactionCount": len(block['transactions'])
        }
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def get_balance(address: str) -> Dict[str, Any]:
    """Get ETH balance for an address"""
    try:
        balance_wei = w3.eth.get_balance(address)
        balance_eth = w3.from_wei(balance_wei, 'ether')
        
        return {
            "address": address,
            "balance_wei": str(balance_wei),
            "balance_eth": str(balance_eth)
        }
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    # Run the server
    mcp.run()
