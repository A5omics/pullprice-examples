# PullPrice for MCP desktop clients

[Download PullPrice 1.5.0](https://github.com/A5omics/pullprice-examples/releases/download/mcp-v1.5.0/pullprice-1.5.0.mcpb) for a client that supports Node.js MCP bundles. It runs over local stdio with Node.js 22.12 or newer. Dependencies are included. The bundle sends requests to api.pull-price.com.

1. Verify the SHA-256 digest against [server.json](server.json) and open the bundle in your client. You can also [install from source](https://api.pull-price.com/agents#mcp).
2. Try `estimateBatchHistory` with two products, 30 refreshes and 30 days. The Free estimate is 60 calls per month including plan checks. Estimates work without a key.
3. For live data, [create a Free key](https://api.pull-price.com/signup?via=agents). Use the client's private PullPrice API key field and restart the connector. Keep keys out of prompts and tool inputs.
4. Ask the client to search for Cloud in Magic set fin-24219, collector number 10. Check the title and set. For the Normal printing, pass the returned card UUID, product 630870 and printing together in `expected_printings` to `getCurrentQuotes`. Skip mismatches. Use `getBatchHistory` for up to 30 days on Free. History can include listings.

For a keyless lookup across seven public checklists, [install PullPrice Public separately](../README.md#install-pullprice-public-in-claude-code).

## Reproduce the release

From the repository root, run the commands below with Python 3.10+, npm and Node.js installed. Use an empty output directory. The build installs locked dependencies with lifecycle scripts disabled, audits them, normalizes ZIP metadata and compares the resulting digest with the registry record.

```sh
python3 mcp/bundle/build.py /tmp/pullprice-bundle
unzip -q /tmp/pullprice-bundle/pullprice-1.5.0.mcpb -d /tmp/pullprice-bundle/test
node /tmp/pullprice-bundle/test/pullprice-mcp.mjs --check
```

The manual GitHub workflow validates the metadata and hosted bundle through the official registry. Submission requires selecting the submit input. It uses repository identity with no stored publisher credentials.
