Still infrastructure. Not you.

On SteamOS after reimage, pacman keyring is often broken. Fix it.

Run exactly, in order:

```bash
sudo steamos-readonly disable

sudo pacman-key --init
sudo pacman-key --populate archlinux
sudo pacman-key --refresh-keys

sudo pacman -S --needed base-devel cmake ninja
```

If it still errors, run this first:

```bash
sudo rm -rf /etc/pacman.d/gnupg
sudo pacman-key --init
sudo pacman-key --populate archlinux
```

Then retry the install.

Do **not** re-enable readonly yet.  
We need cmake installed before we lock again.

Paste the first error line if any command fails.