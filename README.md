# Reactive Plans

Examples built on a conversation with Emily Arnold and Dominic Oram

1. Run a tiled server.

```sh
uv run tiled serve catalog --temp --api-key secret
```

2. Create "raw" and "processed" containers in tiled.

```sh
uv run setup_tiled.py
```

3. Run the analysis server.

```sh
uv run uvicorn server:app --port 8001
```

4. Run the bluesky example.

```sh
uv run example1.py
```
