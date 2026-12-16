import pytest

from ansible_collections.cci_moc.stateful_switches.plugins.filter import cisco_nxos


@pytest.fixture
def running_config():
    return "\n".join(
        [
            "system default switchport",
            "",
            "vlan 1,10,105",
            "vlan 10",
            "  name CSAIL-MAIN",
            "vlan 105",
            "  name MOC-BU-PUBLIC",
            "",
            "vrf context management",
            "",
            "interface Ethernet1/1",
            "  description Test interface",
            "  switchport mode trunk",
            "  switchport access vlan 1",
            "  switchport trunk allowed vlan 10,105",
            "  speed 40000",
            "  no negotiate auto",
            "",
            "interface Ethernet1/2",
            "  shutdown",
            "",
            "no system default switchport shutdown",
        ]
    )


def test_removeOldLines_no_interface_no_vlan(running_config):
    expected_config = [
        "system default switchport",
        "",
        "vrf context management",
        "",
        "no system default switchport shutdown",
    ]
    res = cisco_nxos.removeOldLines(running_config, {}, {})
    assert res == expected_config


def test_removeOldLines_no_vlan(running_config):
    expected_config = [
        "system default switchport",
        "",
        "vrf context management",
        "",
        "interface Ethernet1/1",
        "  description Test interface",
        "  switchport mode trunk",
        "  switchport access vlan 1",
        "  switchport trunk allowed vlan 10,105",
        "  speed 40000",
        "  no negotiate auto",
        "",
        "no system default switchport shutdown",
    ]
    res = cisco_nxos.removeOldLines(
        running_config, {"Ethernet1/1": {"managed": True}}, {}
    )
    assert res == expected_config


def test_removeOldLines_no_interface(running_config):
    expected_config = [
        "system default switchport",
        "",
        "vlan 10",
        "  name CSAIL-MAIN",
        "vrf context management",
        "",
        "no system default switchport shutdown",
    ]
    res = cisco_nxos.removeOldLines(running_config, {}, {10: {"managed": True}})
    assert res == expected_config


# fmt: off
@pytest.mark.parametrize(
    "vlan_list_str, vlan_list_expected",
    [
        ("vlan 1",                  ["1"]),
        ("vlan 1,2,3",              ["1", "2", "3"]),
        ("vlan 1-3",                ["1", "2", "3"]),
        ("vlan 1,2-4,5",            ["1", "2", "3", "4", "5"]),
        ("vlan 1,2\nvlan 3,4\n",    ["1", "2"]),
    ],
)
# fmt: on
def test_getVLANList(vlan_list_str, vlan_list_expected):
    res = cisco_nxos.getVLANList(vlan_list_str)
    assert res == vlan_list_expected


def test_generateVLANConfig():
    vlans = {10: {"name": "example-vlan", "description": "Example vlan"}}
    res = cisco_nxos.generateVLANConfig(vlans)
    assert res == ["", "vlan 10", "  name example-vlan"]


@pytest.mark.parametrize(
    "iface_config, expected_config",
    [
        (
            {"Ethernet 1/1": {"enabled": True}},
            ["", "interface Ethernet 1/1", "  no shutdown"],
        ),
        (
            {"Ethernet 1/1": {"enabled": False}},
            ["", "interface Ethernet 1/1", "  shutdown"],
        ),
        (
            {"Ethernet 1/1": {"autoneg": True}},
            ["", "interface Ethernet 1/1", "  speed auto"],
        ),
        (
            {"Ethernet 1/1": {"autoneg": False}},
            ["", "interface Ethernet 1/1", "  no negotiate auto"],
        ),
        (
            {"Ethernet 1/1": {"fanout": {"type": "quad", "speed": "25G"}}},
            [
                "",
                "interface breakout module 1 port 1 map 25G-4x",
            ],
        ),
        (
            {"port-channel1": {"lag-members": ["Ethernet 1/1", "Ethernet 1/2"]}},
            [
                "",
                "interface port-channel1",
                "",
                "interface Ethernet 1/1",
                "  channel-group 1 mode on",
                "",
                "interface Ethernet 1/2",
                "  channel-group 1 mode on",
            ],
        ),
    ],
)
def test_generateINTFConfig(iface_config, expected_config):
    res = cisco_nxos.generateINTFConfig(iface_config)
    assert res == expected_config


@pytest.mark.parametrize(
    "fields, expected_allowed",
    [
        # The untagged vlan is added to the allowed list
        (
            {"portmode": "hybrid", "untagged": 2326, "tagged": [2327]},
            "  switchport trunk allowed vlan 2327,2326",
        ),
        # The untagged vlan is not repeated when it is already tagged
        (
            {"portmode": "hybrid", "untagged": 2326, "tagged": [2326, 2327]},
            "  switchport trunk allowed vlan 2326,2327",
        ),
        # or when a tagged range covers it
        (
            {"portmode": "hybrid", "untagged": 2326, "tagged": ["2325:2327"]},
            "  switchport trunk allowed vlan 2325,2326,2327",
        ),
        # Without tagged vlans, only the untagged vlan is allowed
        (
            {"portmode": "hybrid", "untagged": 2326},
            "  switchport trunk allowed vlan 2326",
        ),
    ],
)
def test_generateINTFConfig_hybrid_allows_untagged(fields, expected_allowed):
    res = cisco_nxos.generateINTFConfig({"Ethernet1/8/1": fields})
    assert res == [
        "",
        "interface Ethernet1/8/1",
        "  switchport mode trunk",
        expected_allowed,
        "  switchport trunk native vlan 2326",
    ]


def test_generateINTFConfig_trunk_without_tagged_has_no_allowed_list():
    res = cisco_nxos.generateINTFConfig({"Ethernet1/1": {"portmode": "trunk"}})
    assert res == ["", "interface Ethernet1/1", "  switchport mode trunk"]


@pytest.mark.parametrize(
    "fields, expected_config",
    [
        (
            {"portmode": "trunk", "tagged": "all"},
            [
                "",
                "interface Ethernet1/1",
                "  switchport mode trunk",
                "  switchport trunk allowed vlan all",
            ],
        ),
        # "all" already includes the untagged vlan of a hybrid port
        (
            {"portmode": "hybrid", "untagged": 100, "tagged": "all"},
            [
                "",
                "interface Ethernet1/1",
                "  switchport mode trunk",
                "  switchport trunk allowed vlan all",
                "  switchport trunk native vlan 100",
            ],
        ),
    ],
)
def test_generateINTFConfig_tagged_all(fields, expected_config):
    res = cisco_nxos.generateINTFConfig({"Ethernet1/1": fields})
    assert res == expected_config
