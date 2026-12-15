(deck@steamdeck llama.cpp)$ sudo rm -rf /var/cache/pacman/pkg/*
sudo pacman -S --needed base-devel cmake ninja
resolving dependencies...
looking for conflicting packages...

Packages (21) autoconf-2.72-1  automake-1.17-1  bison-3.8.2-8  cppdap-1.58.0-2  debugedit-5.1-1  fakeroot-1.36.2-1
              flex-2.6.4-5  gcc-14.2.1+r134+gab884fffe3fc-2  groff-1.23.0-7  libisl-0.27-1  libmpc-1.3.1-2
              libuv-1.49.2-1  m4-1.4.19-3  make-4.4.1-2  patch-2.7.6-10  pkgconf-2.3.0-1  rhash-1.4.4-1
              texinfo-7.1.1-1  base-devel-1-2  cmake-3.31.3-1  ninja-1.12.1-2

Total Download Size:    72.13 MiB
Total Installed Size:  318.01 MiB

:: Proceed with installation? [Y/n] y
:: Retrieving packages...
 autoconf-2.72-1-any                      650.5 KiB  1699 KiB/s 00:00 [#######################################] 100%
 cppdap-1.58.0-2-x86_64                   326.9 KiB   845 KiB/s 00:00 [#######################################] 100%
 make-4.4.1-2-x86_64                      523.8 KiB  1309 KiB/s 00:00 [#######################################] 100%
 automake-1.17-1-any                      626.6 KiB  1540 KiB/s 00:00 [#######################################] 100%
 libisl-0.27-1-x86_64                     886.4 KiB  2.11 MiB/s 00:00 [#######################################] 100%
 bison-3.8.2-8-x86_64                     766.3 KiB  1838 KiB/s 00:00 [#######################################] 100%
 texinfo-7.1.1-1-x86_64                  1707.7 KiB  3.94 MiB/s 00:00 [#######################################] 100%
 cmake-3.31.3-1-x86_64                     12.0 MiB  19.3 MiB/s 00:01 [#######################################] 100%
 libuv-1.49.2-1-x86_64                    251.8 KiB  1423 KiB/s 00:00 [#######################################] 100%
 groff-1.23.0-7-x86_64                      2.3 MiB  3.03 MiB/s 00:01 [#######################################] 100%
 rhash-1.4.4-1-x86_64                     172.9 KiB   977 KiB/s 00:00 [#######################################] 100%
 m4-1.4.19-3-x86_64                       246.0 KiB  1134 KiB/s 00:00 [#######################################] 100%
 flex-2.6.4-5-x86_64                      307.5 KiB  1337 KiB/s 00:00 [#######################################] 100%
 ninja-1.12.1-2-x86_64                    158.1 KiB   687 KiB/s 00:00 [#######################################] 100%
 patch-2.7.6-10-x86_64                     93.0 KiB   392 KiB/s 00:00 [#######################################] 100%
 libmpc-1.3.1-2-x86_64                     85.2 KiB   377 KiB/s 00:00 [#######################################] 100%
 fakeroot-1.36.2-1-x86_64                  76.6 KiB   521 KiB/s 00:00 [#######################################] 100%
 pkgconf-2.3.0-1-x86_64                    61.8 KiB   277 KiB/s 00:00 [#######################################] 100%
 base-devel-1-2-any                         2.1 KiB  11.7 KiB/s 00:00 [#######################################] 100%
 gcc-14.2.1+r134+gab884fffe3fc-2-x86_64    51.1 MiB  41.2 MiB/s 00:01 [#######################################] 100%
 debugedit-5.1-1-x86_64                    43.6 KiB   118 KiB/s 00:00 [#######################################] 100%
 Total (21/21)                             72.1 MiB  47.4 MiB/s 00:02 [#######################################] 100%
(21/21) checking keys in keyring                                      [#######################################] 100%
(21/21) checking package integrity                                    [#######################################] 100%
(21/21) loading package files                                         [#######################################] 100%
(21/21) checking for file conflicts                                   [#######################################] 100%
(21/21) checking available disk space                                 [#######################################] 100%
:: Processing package changes...
( 1/21) installing m4                                                 [#######################################] 100%
( 2/21) installing autoconf                                           [#######################################] 100%
( 3/21) installing automake                                           [#######################################] 100%
( 4/21) installing bison                                              [#######################################] 100%
( 5/21) installing debugedit                                          [#######################################] 100%
( 6/21) installing fakeroot                                           [#######################################] 100%
( 7/21) installing flex                                               [#######################################] 100%
( 8/21) installing libmpc                                             [#######################################] 100%
( 9/21) installing libisl                                             [#######################################] 100%
(10/21) installing gcc                                                [#######################################] 100%
Optional dependencies for gcc
    lib32-gcc-libs: for generating code for 32-bit ABI [installed]
(11/21) installing groff                                              [#######################################] 100%
Optional dependencies for groff
    netpbm: for use together with man -H command interaction in browsers
    psutils: for use together with man -H command interaction in browsers
    libxaw: for gxditview [installed]
    perl-file-homedir: for use with glilypond
(12/21) installing make                                               [#######################################] 100%
(13/21) installing patch                                              [#######################################] 100%
Optional dependencies for patch
    ed: for patch -e functionality
(14/21) installing pkgconf                                            [#######################################] 100%
(15/21) installing texinfo                                            [#######################################] 100%
Optional dependencies for texinfo
    perl-archive-zip: EPUB file output via texi2any
(16/21) installing base-devel                                         [#######################################] 100%
(17/21) installing cppdap                                             [#######################################] 100%
(18/21) installing libuv                                              [#######################################] 100%
(19/21) installing rhash                                              [#######################################] 100%
(20/21) installing cmake                                              [#######################################] 100%
Optional dependencies for cmake
    make: for unix Makefile generator [installed]
    ninja: for ninja generator [pending]
    qt6-base: cmake-gui [installed]
(21/21) installing ninja                                              [#######################################] 100%
:: Running post-transaction hooks...
(1/5) Arming ConditionNeedsUpdate...
(2/5) Updating the MIME type database...
(3/5) Updating icon theme caches...
(4/5) Updating the info directory file...
(5/5) Updating the desktop file MIME type cache...
(deck@steamdeck llama.cpp)$ 