sudo steamos-readonly disable

sudo pacman-key --init
sudo pacman-key --populate archlinux
sudo pacman-key --refresh-keys

sudo pacman -S --needed base-devel cmake ninja