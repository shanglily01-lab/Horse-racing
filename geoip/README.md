# Offline visit geolocation

The two unmodified XDB v3 files come from [ip2region](https://github.com/lionsoul2014/ip2region/tree/master/data).
See [upstream license](LICENSE.md). Git blob IDs for the files packaged here follow.

- ip2region_v4.xdb 0a83942b83ee09a0d9abb632ef63775a417ccbfd
- ip2region_v6.xdb a65bdc5ab95f9eb03b58e61462a52a47bea2eaaa

To refresh, replace both files with compatible upstream IPv4/IPv6 releases, update the blob IDs,
run the visit tests and restart the service. The read-only maps and result cache are process-local.
Existing meaningful region labels in SQLite take precedence. The bundled data is approximate
and can be stale, especially for mobile networks, VPNs and hosting providers.
