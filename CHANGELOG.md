# Changelog

## 0.2.2

- Fixed NXOS hybrid ports not allowing their untagged (native) vlan, which dropped untagged traffic
- A NXOS hybrid port without tagged vlans now carries only its untagged vlan, like OS9 and NVUE, instead of every vlan
- Fixed `tagged: "all"` on NXOS ports rendering an invalid allowed vlan list

## 0.2.1

- Fixed old breakout port handling for Cumulus driver

## 0.2.0

- Configure roles are more generic
- The save and hwinfo roles support Cisco NXOS and NVIDIA Cumulus Linux (NVUE)

## 0.1.0

- Initial release
