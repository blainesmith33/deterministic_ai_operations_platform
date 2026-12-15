The `TARGET_HOSTKEY_SHA256` is correctly set. Since it's still not printing anything during the diagnostic process, we can add a debug print inside the script to make sure that the key verification process is being reached.

Please add this snippet after the line that checks the `TARGET_HOSTKEY_SHA256` in the script:

```python
print(f"Checking remote identity for {TARGET} with expected fingerprint: {os.environ['TARGET_HOSTKEY_SHA256']}")
```

This will confirm if the identity check is being performed.

Once added, re-run the script and see if you get the fingerprint verification message in the output. Let me know what it prints!