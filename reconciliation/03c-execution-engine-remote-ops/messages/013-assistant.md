Good. This is the known SteamOS key mismatch. Fix is to trust the SteamOS builder key, not Arch’s.

Run:

```bash
sudo pacman-key --recv-key AF1D2199EF0A3CCF
sudo pacman-key --lsign-key AF1D2199EF0A3CCF
```

Then clear the broken cache and retry:

```bash
sudo rm -rf /var/cache/pacman/pkg/*
sudo pacman -S --needed base-devel cmake ninja
```

If it still complains about GitLab CI Package Builder, also run:

```bash
sudo pacman-key --recv-key 9D1F1F6B7B6D1F6B
sudo pacman-key --lsign-key 9D1F1F6B7B6D1F6B
```

Then rerun the install.

Paste the first error if it fails again.