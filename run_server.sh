#!/bin/bash
# Script to run the Sepolia MCP server

echo "🚀 Starting Sepolia MCP Server"
echo "================================"

# Load .env file if it exists
if [ -f ".env" ]; then
    echo "📄 Loading configuration from .env file"
    export $(grep -v '^#' .env | xargs)
else
    echo "📄 No .env file found, using environment variables"
fi

# Check if SEPOLIA_RPC_URL is set
if [ -z "$SEPOLIA_RPC_URL" ]; then
    echo "⚠️  SEPOLIA_RPC_URL not set!"
    echo ""
    echo "Please either:"
    echo "1. Create a .env file with:"
    echo "   SEPOLIA_RPC_URL=https://sepolia.infura.io/v3/YOUR_KEY"
    echo ""
    echo "2. Or set it as an environment variable:"
    echo "   export SEPOLIA_RPC_URL='https://sepolia.infura.io/v3/YOUR_KEY'"
    echo ""
    echo "3. Or run with:"
    echo "   SEPOLIA_RPC_URL='https://sepolia.infura.io/v3/YOUR_KEY' ./run_server.sh"
    exit 1
fi

echo "🔗 Using RPC URL: $SEPOLIA_RPC_URL"
echo "📡 Server will communicate via stdio (JSON-RPC 2.0)"
echo "🛑 Press Ctrl+C to stop the server"
echo ""

# Run the FastMCP server
python mcp_sepolia_server_fastmcp.py
