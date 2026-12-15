It seems like you weren't prompted with an error related to the mismatched fingerprint. This means the fingerprint validation is not working as expected.

Let’s confirm the following:
1. Make sure the `TARGET_HOSTKEY_SHA256` is correctly set to a known, invalid fingerprint.
2. Ensure the `_verify_remote_host_pinned()` method in your script is executing as expected.

If you want, I can walk you through debugging the verification code or help you adjust the logic for pinning. Let me know if you'd like to proceed that way!