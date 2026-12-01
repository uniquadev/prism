# vivado -mode batch -source bit2mcs.tcl -tclargs <in.bit> <out.mcs>
# U280 flash layout used by OpenNIC (script/build.tcl, _do_post_impl) and by OCT:
# 128 MB SPIx4 configuration memory, user bitstream at 0x01002000.
lassign $argv bit_file mcs_file
write_cfgmem -force -format mcs -size 128 -interface SPIx4 \
    -loadbit "up 0x01002000 $bit_file" -file $mcs_file
