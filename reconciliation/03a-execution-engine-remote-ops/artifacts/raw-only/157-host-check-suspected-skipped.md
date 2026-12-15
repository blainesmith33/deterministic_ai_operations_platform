It looks like there was no output indicating the key verification step. I believe the verification check may have been skipped.

Let's confirm the configuration is correct:

1. Verify you set `TARGET_HOSTKEY_SHA256` correctly (it should be exported in the current shell session).
2. Ensure the environment variable is available by running:

```bash
echo $TARGET_HOSTKEY_SHA256
```

This should output:

```
SHA256:[REDACTED_HOST_KEY_FINGERPRINT]
```

### Next step:
Please run this again, but let's make sure the export persists in the current session by using `env`:

```bash
env | grep TARGET_HOSTKEY_SHA256
```

If it shows up correctly, we should see the remote identity check printed.