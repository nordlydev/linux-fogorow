#!/usr/bin/env bash
# Repack the stock fogorow boot images with the kernel, DTB and DTBO built in out/.
# Output in dist/: boot.img, vendor_boot.img, dtbo.img, a tarball and SHA256SUMS.
set -euo pipefail
OUT=${OUT:-out} FW=${FW:-fw} DIST=${DIST:-dist} WORK=${WORK:-work}
DTS="$OUT/arch/arm64/boot/dts/mediatek"
rm -rf "$WORK" && mkdir -p "$DIST" "$WORK"/{boot,vboot,mods} tools
[ -d tools/mkbootimg ] || git clone -q --depth 1 https://android.googlesource.com/platform/system/tools/mkbootimg tools/mkbootimg
[ -d tools/avb ] || git clone -q --depth 1 https://android.googlesource.com/platform/external/avb tools/avb
[ -d tools/libufdt ] || git clone -q --depth 1 https://android.googlesource.com/platform/system/libufdt tools/libufdt
MKB=tools/mkbootimg

# boot.img: swap the kernel, keep the stock ramdisk, header version and cmdline.
python3 "$MKB/unpack_bootimg.py" --boot_img "$FW/boot.img" --out "$WORK/boot" --format=mkbootimg > "$WORK/boot.args"
case "$(head -c4 "$WORK/boot/kernel" | od -An -tx1 | tr -d ' \n')" in
  1f8b*)    echo "stock kernel: gzip"; cp "$OUT/arch/arm64/boot/Image.gz" "$WORK/boot/kernel" ;;
  02214c18) echo "stock kernel: lz4";  lz4 -f -l -12 "$OUT/arch/arm64/boot/Image" "$WORK/boot/kernel" ;;
  *)        echo "stock kernel: raw";  cp "$OUT/arch/arm64/boot/Image" "$WORK/boot/kernel" ;;
esac
eval "python3 $MKB/mkbootimg.py $(cat "$WORK/boot.args") --output $DIST/boot.img"

# vendor_boot.img: swap the DTB, keep the stock vendor ramdisk.
python3 "$MKB/unpack_bootimg.py" --boot_img "$FW/vendor_boot.img" --out "$WORK/vboot" --format=mkbootimg > "$WORK/vboot.args"
cp "$DTS/mt6768.dtb" "$WORK/vboot/dtb"
eval "python3 $MKB/mkbootimg.py $(cat "$WORK/vboot.args") --vendor_boot $DIST/vendor_boot.img"

# dtbo.img from the P325A overlay.
python3 tools/libufdt/utils/src/mkdtboimg.py create "$DIST/dtbo.img" "$DTS/p325a.dtbo"

# Pad to the stock partition sizes with an unsigned AVB hash footer.
for p in boot vendor_boot dtbo; do
  [ -f "$FW/$p.img" ] || continue
  python3 tools/avb/avbtool.py add_hash_footer --image "$DIST/$p.img" \
    --partition_name "$p" --partition_size "$(stat -c%s "$FW/$p.img")"
done
[ -f "$FW/vbmeta.img" ] && cp "$FW/vbmeta.img" "$DIST/vbmeta-stock.img"

# Tarball: kernel, DTBs, config, symbols and stripped modules.
make O="$OUT" INSTALL_MOD_PATH="$PWD/$WORK/mods" INSTALL_MOD_STRIP=1 modules_install >/dev/null
cp "$OUT"/arch/arm64/boot/Image{,.gz} "$DTS/mt6768.dtb" "$DTS/p325a.dtbo" "$OUT/System.map" "$WORK/mods/"
cp "$OUT/.config" "$WORK/mods/kernel.config"
tar -C "$WORK/mods" -czf "$DIST/fogorow-5.15-kernel.tar.gz" .
(cd "$DIST" && sha256sum * > SHA256SUMS)
ls -l "$DIST"
