from tiled.client import from_uri


client = from_uri("http://localhost:8000", api_key="secret")
client.create_container("raw", specs=["CatalogOfBlueskyRuns"])
client.create_container("processed")
