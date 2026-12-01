#!/usr/bin/env bash
# Write an .mcs to the U280 flash and boot the card from it, the way OCT loads
# custom (non-XRT) designs: xbflash2 over PCIe, then config-fpga.
#     flash_mcs.sh <file.mcs> [config-fpga private key]
# Make the .mcs with bit2mcs.tcl or take it from the release. The private key
# is the one OCT registered for config-fpga; without it, flash and then
# power-cycle the node from the CloudLab portal.
set -euo pipefail

mcs=${1:?usage: flash_mcs.sh <file.mcs> [config-fpga private key]}
key=${2:-}
[ -f "$mcs" ] || { echo "No such file: $mcs"; exit 1; }
[ -z "$key" ] || [ -f "$key" ] || { echo "No such key: $key"; exit 1; }

card() { lspci -d 10ee: | awk 'NR==1 {print $1}'; }

# xbflash2 works only while the card runs the factory (golden) image, which has
# a PCIe endpoint. PRISM has none, so after PRISM the card is not on the bus.
golden=""
if [ -n "$(card)" ]; then
    golden=$(sudo /opt/xilinx/xrt/bin/xbmgmt examine 2>/dev/null | grep -o 'xilinx_u280_GOLDEN_[0-9]*' || true)
fi
if [ -z "$golden" ]; then
    echo "The card is not on the factory image."
    [ -n "$key" ] || { echo "Pass the config-fpga key to reset it: flash_mcs.sh $mcs <key>"; exit 1; }
    echo "Resetting it with config-fpga (a few minutes) ..."
    # The server does not answer a key it does not know, and config-fpga waits forever.
    timeout 600 config-fpga reset "$key" || {
        echo "No answer to the reset: OCT has probably not registered this key."
        echo "Use another node, or wait until OCT registers the key."
        exit 1
    }
fi
bdf=$(card)
[ -n "$bdf" ] || { echo "No Xilinx card on PCIe after the reset."; exit 1; }
echo "Card at $bdf"

# Root may not read the private workspace on NFS: flash from local disk.
local_copy=/tmp/$(basename "$mcs")
cp "$mcs" "$local_copy"
echo "Writing $(basename "$mcs") to the card's flash (a few minutes) ..."
printf 'Y\n' | sudo xbflash2 program --spi --image "$local_copy" -d "$bdf" --bar 2
rm -f "$local_copy"

if [ -n "$key" ]; then
    echo "Booting the card from flash ..."
    timeout 600 config-fpga boot "$key" || {
        echo "No answer to the boot: power-cycle the node from the CloudLab portal instead."
        exit 1
    }
    lspci -d 10ee: || echo "No PCIe function now: expected for PRISM."
else
    echo "Flash written. Power-cycle the node from the CloudLab portal to load it."
fi
