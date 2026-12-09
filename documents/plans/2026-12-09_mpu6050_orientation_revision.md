# Plan: MPU6050 axis sign flip (chip X and Y read negative)

**Author:** Claude. **Date:** 2026-12-09. **Amends:** `2026-12-07_mpu6050_offset_firmware.md`. Supersedes the earlier version of this file, which changed the paper's axes instead.

## Decision

The paper keeps its frame: **+X up, +Y to the front, +Z outward**, gravity about +9.81 m/s² on X. As mounted, the chip's own X and Y read the opposite sign, so the firmware multiplies X and Y by −1 right after each read (`SIGN_X = SIGN_Y = −1`). Z is unchanged. Nothing in the proposal draft needs to change.

## Firmware

- `codes/calibration/mpu6050_offset/mpu6050_offset.ino`: sign flip on read; all printed values, offsets and the CSV are in the paper's frame. Orientation guard is the original one (X mean ≥ 7, Y and Z within 3).
- The **data-collection (vibration node) firmware must apply the same flip**, and the offsets must come from a run of this sketch, so signs agree.
- `mpu6050_check` prints raw chip values (a 1 g magnitude check); it is not flipped and needs no change.

## Optional sentence for the draft

"The sensor's X and Y axes are inverted relative to the frame above because of how the module is mounted; the firmware multiplies both by −1 so that all reported values follow this frame."

## Done when

A bench run with the sensor mounted shows X ≈ +9.81, Y and Z ≈ 0 before correction, no warning, and corrected means near 0 in the check.
