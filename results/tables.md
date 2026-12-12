| Config | Set | n | Passed | Pass rate | Infra excluded | Ref. cost $ | $/passed task | Opus 5 est. $ | Cache hit | Call median s | Call p90 s | Switches | Ceiling hits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | heldout | 5 | 1 | 0.20 | 0 | 0.3674 | 0.3674 | 7.22 | 0.75 | 1.8 | 4.2 | 0 | 0 |
| A | tuning | 8 | 3 | 0.38 | 0 | 0.4119 | 0.1373 | 8.05 | 0.48 | 3.3 | 7.7 | 0 | 0 |
| B | heldout | 5 | 1 | 0.20 | 0 | 0.4016 | 0.4016 | 13.55 | 0.96 | 3.2 | 13.2 | 0 | 2 |
| B | tuning | 8 | 3 | 0.38 | 0 | 0.3153 | 0.1051 | 12.21 | 0.94 | 3.5 | 21.5 | 0 | 2 |
| B0 | other | 1 | 0 | 0.00 | 0 | 0.0780 | n/a | 2.59 | 0.95 | 2.0 | 5.5 | 0 | 0 |
| B0 | tuning | 7 | 3 | 0.43 | 1 | 0.4578 | 0.1526 | 16.03 | 0.96 | 2.8 | 7.7 | 0 | 0 |
| D | heldout | 5 | 2 | 0.40 | 0 | 0.4506 | 0.2253 | 10.70 | 0.80 | 2.2 | 6.0 | 15 | 0 |
| D | tuning | 8 | 3 | 0.38 | 0 | 0.3069 | 0.1023 | 7.54 | 0.68 | 2.1 | 11.3 | 20 | 0 |
| D-inject | other | 5 | 3 | 0.60 | 0 | 0.1190 | 0.0397 | 2.48 | 0.50 | 1.9 | 16.5 | 5 | 4 |
| D-inject | tuning | 5 | 1 | 0.20 | 0 | 0.1118 | 0.1118 | 2.90 | 0.64 | 2.1 | 12.8 | 9 | 5 |
| E | tuning | 8 | 3 | 0.38 | 0 | 0.4244 | 0.1415 | 13.38 | 0.89 | 2.8 | 17.7 | 13 | 0 |
| F | tuning | 5 | 2 | 0.40 | 3 | 0.2327 | 0.1164 | 4.52 | 0.73 | n/a | n/a | 0 | 0 |

| Config | Set | Passed | Cached input $ | Uncached input $ | Output $ | Total $ | Cached input $/passed | Uncached input $/passed | Output $/passed | $/passed task |
|---|---|---|---|---|---|---|---|---|---|---|
| A | heldout | 1/5 | 0.0757 | 0.2527 | 0.0390 | 0.3674 | 0.0757 | 0.2527 | 0.0390 | 0.3674 |
| A | tuning | 3/8 | 0.0306 | 0.3256 | 0.0557 | 0.4119 | 0.0102 | 0.1085 | 0.0186 | 0.1373 |
| B | heldout | 1/5 | 0.3716 | 0.0152 | 0.0148 | 0.4016 | 0.3716 | 0.0152 | 0.0148 | 0.4016 |
| B | tuning | 3/8 | 0.2831 | 0.0182 | 0.0140 | 0.3153 | 0.0944 | 0.0061 | 0.0047 | 0.1051 |
| B0 | other | 0/1 | 0.0723 | 0.0038 | 0.0018 | 0.0780 | n/a | n/a | n/a | n/a |
| B0 | tuning | 3/7 | 0.4205 | 0.0183 | 0.0190 | 0.4578 | 0.1402 | 0.0061 | 0.0063 | 0.1526 |
| D | heldout | 2/5 | 0.1362 | 0.2808 | 0.0336 | 0.4506 | 0.0681 | 0.1404 | 0.0168 | 0.2253 |
| D | tuning | 3/8 | 0.0567 | 0.2100 | 0.0402 | 0.3069 | 0.0189 | 0.0700 | 0.0134 | 0.1023 |
| D-inject | other | 3/5 | 0.0092 | 0.0854 | 0.0244 | 0.1190 | 0.0031 | 0.0285 | 0.0081 | 0.0397 |
| D-inject | tuning | 1/5 | 0.0176 | 0.0739 | 0.0202 | 0.1118 | 0.0176 | 0.0739 | 0.0202 | 0.1118 |
| E | tuning | 3/8 | 0.2363 | 0.1635 | 0.0246 | 0.4244 | 0.0788 | 0.0545 | 0.0082 | 0.1415 |
| F | tuning | 2/5 | 0.0416 | 0.1517 | 0.0395 | 0.2327 | 0.0208 | 0.0758 | 0.0197 | 0.1164 |

| Config/set | Google calls after a signature rewrite | Read cache | Missed: first call after switch (cold, expected) | Missed: other |
|---|---|---|---|---|
| D-inject/other | 69 | 49 | 5 | 15 |
| D-inject/tuning | 43 | 31 | 7 | 5 |
| D/heldout | 104 | 85 | 9 | 10 |
| D/tuning | 151 | 121 | 11 | 19 |
| E/tuning | 38 | 25 | 8 | 5 |

| Set | Config vs A | Tasks in common | Mean diff | 95% CI (bootstrap) | Discordant | Smallest detectable drop (conservative) |
|---|---|---|---|---|---|---|
| tuning | B | 8 | 0.00 | [+0.00, +0.00] | 0 | 0.70 |
| tuning | B0 | 7 | 0.00 | [+0.00, +0.00] | 0 | 0.75 |
| tuning | D | 8 | 0.00 | [+0.00, +0.00] | 0 | 0.70 |
| tuning | D-inject | 5 | -0.20 | [-0.60, +0.00] | 1 | 0.89 |
| tuning | E | 8 | 0.00 | [+0.00, +0.00] | 0 | 0.70 |
| tuning | F | 5 | 0.00 | [+0.00, +0.00] | 0 | 0.89 |
| heldout | B | 5 | 0.00 | [+0.00, +0.00] | 0 | 0.89 |
| heldout | D | 5 | 0.20 | [+0.00, +0.60] | 1 | 0.89 |

| Config | Calls with an estimate | Estimated $ | Reported $ (input side) | Median abs. rel. error | p90 | Switches checked | Assumed cold, cache reported | Assumed warm, no cache |
|---|---|---|---|---|---|---|---|---|
| D | 430 | 0.4894 | 0.6833 | 0.17 | 0.65 | 36 | 0 | 10 |
| E | 491 | 0.4260 | 0.4093 | 0.07 | 0.22 | 13 | 0 | 1 |

| Config | Set | Task | Trial | Reward | Infra | Calls | Mix | Ref. cost $ | Switches |
|---|---|---|---|---|---|---|---|---|---|
| A | tuning | con__nwb2bids-347_interface | 2026-12-11__23-33-08/con__nwb2bids-347_interface__kHqmpRt (counted) | 0.0 |  | 22 | {'google': 22} | 0.0440 | 0 |
| A | heldout | copier-org__copier-2646 | 2026-12-12__14-12-51/copier-org__copier-2646__Qa3g3yz (counted) | 0.0 |  | 49 | {'google': 49} | 0.1339 | 0 |
| A | tuning | delgan__loguru-1425 | 2026-12-11__22-49-36/delgan__loguru-1425__RhW4H4r | None | RuntimeError | 0 | {} | 0.0000 | 0 |
| A | tuning | delgan__loguru-1425 | 2026-12-11__23-00-42/delgan__loguru-1425__P3D28gx (counted) | 1.0 |  | 18 | {'google': 18} | 0.0247 | 0 |
| A | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-11__23-33-08/jmcgeheeiv__pyfakefs-1286__E5v4mC7 | None | EnvironmentStartTimeoutError | 0 | {} | 0.0000 | 0 |
| A | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-12__07-43-58/jmcgeheeiv__pyfakefs-1286__RsSUuwz (counted) | 1.0 |  | 23 | {'google': 23} | 0.1353 | 0 |
| A | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-11__23-33-08/modelcontextprotocol__python-sdk__j4Vo5w3 | None | EnvironmentStartTimeoutError | 0 | {} | 0.0000 | 0 |
| A | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-12__07-43-58/modelcontextprotocol__python-sdk__SsxRLYN | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| A | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-12__09-27-27/modelcontextprotocol__python-sdk__TsroYtE (counted) | 1.0 |  | 35 | {'google': 35} | 0.0410 | 0 |
| A | tuning | narwhals-dev__narwhals-3478 | 2026-12-11__23-33-08/narwhals-dev__narwhals-3478__WBEpEkp | None | EnvironmentStartTimeoutError | 0 | {} | 0.0000 | 0 |
| A | tuning | narwhals-dev__narwhals-3478 | 2026-12-12__07-43-58/narwhals-dev__narwhals-3478__qTLCWpj (counted) | 0.0 |  | 31 | {'google': 31} | 0.0366 | 0 |
| A | heldout | nesquena__hermes-webui-330_interface | 2026-12-12__14-12-51/nesquena__hermes-webui-330_inter__hZDjJkT (counted) | 0.0 |  | 32 | {'google': 32} | 0.1550 | 0 |
| A | heldout | olofk__fusesoc-776_interface | 2026-12-12__14-12-51/olofk__fusesoc-776_interface__wWYdykm (counted) | 1.0 |  | 19 | {'google': 19} | 0.0283 | 0 |
| A | tuning | opsmill__infrahub-8407 | 2026-12-11__23-33-22/opsmill__infrahub-8407__dzwFzEa | None | EnvironmentStartTimeoutError | 0 | {} | 0.0000 | 0 |
| A | tuning | opsmill__infrahub-8407 | 2026-12-12__08-34-56/opsmill__infrahub-8407__eBysBPK (counted) | 0.0 |  | 13 | {'google': 13} | 0.0380 | 0 |
| A | heldout | pyinfra-dev__pyinfra-1679_interface | 2026-12-12__14-12-51/pyinfra-dev__pyinfra-1679_interf__g82x4aN (counted) | 0.0 |  | 15 | {'google': 15} | 0.0241 | 0 |
| A | tuning | run-llama__llama_index-20748_interface | 2026-12-11__23-33-22/run-llama__llama_index-20748_int__TWCPAyB | None | EnvironmentStartTimeoutError | 0 | {} | 0.0000 | 0 |
| A | tuning | run-llama__llama_index-20748_interface | 2026-12-12__08-34-56/run-llama__llama_index-20748_int__ygygRaP (counted) | 0.0 |  | 10 | {'google': 10} | 0.0213 | 0 |
| A | heldout | sigma67__ytmusicapi-909_interface | 2026-12-12__14-12-51/sigma67__ytmusicapi-909_interfac__SvTEfqr (counted) | 0.0 |  | 18 | {'google': 18} | 0.0260 | 0 |
| A | tuning | strands-agents__sdk-python-1719 | 2026-12-11__23-33-22/strands-agents__sdk-python-1719__FgM7Ba5 | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| A | tuning | strands-agents__sdk-python-1719 | 2026-12-12__08-34-56/strands-agents__sdk-python-1719__PWzHXTn (counted) | 0.0 |  | 23 | {'google': 23} | 0.0710 | 0 |
| B | tuning | con__nwb2bids-347_interface | 2026-12-12__01-31-10/con__nwb2bids-347_interface__SLBQDvU (counted) | 0.0 |  | 137 | {'nvidia': 137} | 0.0644 | 0 |
| B | heldout | copier-org__copier-2646 | 2026-12-12__16-23-14/copier-org__copier-2646__87NyXnr (counted) | 0.0 |  | 151 | {'nvidia': 151} | 0.1612 | 0 |
| B | tuning | delgan__loguru-1425 | 2026-12-12__01-31-10/delgan__loguru-1425__hBvz644 (counted) | 1.0 |  | 83 | {'nvidia': 83} | 0.0199 | 0 |
| B | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-12__01-31-10/jmcgeheeiv__pyfakefs-1286__VihkRV8 (counted) | 1.0 |  | 150 | {'nvidia': 150} | 0.0568 | 0 |
| B | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-12__01-31-10/modelcontextprotocol__python-sdk__HzjTmUj (counted) | 1.0 |  | 72 | {'nvidia': 72} | 0.0233 | 0 |
| B | tuning | narwhals-dev__narwhals-3478 | 2026-12-12__01-31-10/narwhals-dev__narwhals-3478__wu6JBvS (counted) | 0.0 |  | 151 | {'nvidia': 151} | 0.0581 | 0 |
| B | heldout | nesquena__hermes-webui-330_interface | 2026-12-11__23-34-11/nesquena__hermes-webui-330_inter__zcte3a4 (counted) | 0.0 |  | 53 | {'nvidia': 53} | 0.0389 | 0 |
| B | heldout | nesquena__hermes-webui-330_interface | 2026-12-12__16-23-14/nesquena__hermes-webui-330_inter__B6ERiap | 0.0 |  | 51 | {'nvidia': 51} | 0.0698 | 0 |
| B | heldout | olofk__fusesoc-776_interface | 2026-12-12__16-23-14/olofk__fusesoc-776_interface__bhgwien (counted) | 1.0 |  | 151 | {'nvidia': 151} | 0.1483 | 0 |
| B | tuning | opsmill__infrahub-8407 | 2026-12-12__01-31-10/opsmill__infrahub-8407__DBNJESJ (counted) | 0.0 |  | 33 | {'nvidia': 33} | 0.0135 | 0 |
| B | heldout | pyinfra-dev__pyinfra-1679_interface | 2026-12-12__16-23-14/pyinfra-dev__pyinfra-1679_interf__i4e7PCD (counted) | 0.0 |  | 40 | {'nvidia': 40} | 0.0222 | 0 |
| B | tuning | run-llama__llama_index-20748_interface | 2026-12-12__01-31-10/run-llama__llama_index-20748_int__uHv99Eh (counted) | 0.0 |  | 90 | {'nvidia': 90} | 0.0385 | 0 |
| B | heldout | sigma67__ytmusicapi-909_interface | 2026-12-11__23-34-11/sigma67__ytmusicapi-909_interfac__9bTk5z6 (counted) | 0.0 |  | 88 | {'nvidia': 88} | 0.0309 | 0 |
| B | heldout | sigma67__ytmusicapi-909_interface | 2026-12-12__16-23-14/sigma67__ytmusicapi-909_interfac__LavaLCA | 0.0 |  | 104 | {'nvidia': 104} | 0.1135 | 0 |
| B | tuning | strands-agents__sdk-python-1719 | 2026-12-12__01-31-10/strands-agents__sdk-python-1719__kPiTCRS (counted) | 0.0 |  | 69 | {'nvidia': 69} | 0.0407 | 0 |
| B0 | other | BerriAI__litellm-14715 | 2026-12-11__13-22-08/BerriAI__litellm-14715__dh8iZJQ (counted) | 0.0 |  | 79 | {'nvidia': 79} | 0.0780 | 0 |
| B0 | tuning | con__nwb2bids-347_interface | 2026-12-11__14-57-02/con__nwb2bids-347_interface__gRiWhxp (counted) | 0.0 |  | 68 | {'nvidia': 68} | 0.0501 | 0 |
| B0 | heldout | copier-org__copier-2646 | 2026-12-11__16-03-20/copier-org__copier-2646__kyuFMeZ | 0.0 | ended on error | 5 | {'nvidia': 5} | 0.0001 | 0 |
| B0 | heldout | copier-org__copier-2646 | 2026-12-11__23-34-11/copier-org__copier-2646__LeusAYK | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| B0 | tuning | delgan__loguru-1425 | 2026-12-11__14-57-02/delgan__loguru-1425__BUzQPCy (counted) | 1.0 |  | 20 | {'nvidia': 20} | 0.0045 | 0 |
| B0 | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-11__14-57-02/jmcgeheeiv__pyfakefs-1286__h6kVvXg (counted) | 1.0 |  | 34 | {'nvidia': 34} | 0.0258 | 0 |
| B0 | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-11__14-57-02/modelcontextprotocol__python-sdk__eZ6vc6M (counted) | 1.0 |  | 42 | {'nvidia': 42} | 0.0133 | 0 |
| B0 | tuning | narwhals-dev__narwhals-3478 | 2026-12-11__14-57-02/narwhals-dev__narwhals-3478__tWtjVX2 (counted) | 0.0 |  | 138 | {'nvidia': 138} | 0.2250 | 0 |
| B0 | heldout | nesquena__hermes-webui-330_interface | 2026-12-11__16-03-20/nesquena__hermes-webui-330_inter__bH9trTC | 0.0 | ended on error | 11 | {'nvidia': 11} | 0.0012 | 0 |
| B0 | heldout | olofk__fusesoc-776_interface | 2026-12-11__16-03-20/olofk__fusesoc-776_interface__gMw8Rqx | 0.0 | ended on error | 22 | {'nvidia': 22} | 0.0024 | 0 |
| B0 | heldout | olofk__fusesoc-776_interface | 2026-12-11__23-34-11/olofk__fusesoc-776_interface__KZd3nyj | None | EnvironmentStartTimeoutError | 0 | {} | 0.0000 | 0 |
| B0 | tuning | opsmill__infrahub-8407 | 2026-12-11__14-57-02/opsmill__infrahub-8407__ErfYVpR (counted) | 0.0 |  | 16 | {'nvidia': 16} | 0.0052 | 0 |
| B0 | heldout | pyinfra-dev__pyinfra-1679_interface | 2026-12-11__16-03-20/pyinfra-dev__pyinfra-1679_interf__WG9XzaS | 0.0 | ended on error | 20 | {'nvidia': 20} | 0.0018 | 0 |
| B0 | heldout | pyinfra-dev__pyinfra-1679_interface | 2026-12-11__23-34-11/pyinfra-dev__pyinfra-1679_interf__TnjV9WZ | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| B0 | tuning | run-llama__llama_index-20748_interface | 2026-12-11__14-57-02/run-llama__llama_index-20748_int__Nkeug8E (counted) | 0.0 |  | 108 | {'nvidia': 108} | 0.1340 | 0 |
| B0 | heldout | sigma67__ytmusicapi-909_interface | 2026-12-11__16-03-20/sigma67__ytmusicapi-909_interfac__HHXpJ2n | 0.0 | ended on error | 7 | {'nvidia': 7} | 0.0001 | 0 |
| B0 | tuning | strands-agents__sdk-python-1719 | 2026-12-11__14-57-02/strands-agents__sdk-python-1719__eMjygZt | 0.0 | ended on error | 506 | {'nvidia': 506} | 1.0807 | 0 |
| D | tuning | con__nwb2bids-347_interface | 2026-12-12__08-34-13/con__nwb2bids-347_interface__o83yea7 (counted) | 0.0 |  | 19 | {'nvidia': 15, 'google': 4} | 0.0115 | 3 |
| D | heldout | copier-org__copier-2646 | 2026-12-12__15-15-31/copier-org__copier-2646__3VoS58H (counted) | 1.0 |  | 40 | {'nvidia': 16, 'google': 24} | 0.0506 | 3 |
| D | tuning | delgan__loguru-1425 | 2026-12-12__08-34-13/delgan__loguru-1425__RwfpKPw (counted) | 1.0 |  | 33 | {'nvidia': 11, 'google': 22} | 0.0299 | 3 |
| D | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-12__07-43-41/jmcgeheeiv__pyfakefs-1286__8xT3pHB | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| D | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-12__08-03-50/jmcgeheeiv__pyfakefs-1286__A6bLkRb | 0.0 | ended on error | 9 | {'nvidia': 8, 'google': 1} | 0.0005 | 1 |
| D | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-12__08-14-09/jmcgeheeiv__pyfakefs-1286__Bcg7pwn (counted) | 1.0 |  | 48 | {'nvidia': 19, 'google': 29} | 0.0617 | 3 |
| D | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-12__08-34-13/modelcontextprotocol__python-sdk__6B5NmXN (counted) | 1.0 |  | 31 | {'nvidia': 12, 'google': 19} | 0.0350 | 3 |
| D | tuning | narwhals-dev__narwhals-3478 | 2026-12-12__08-34-13/narwhals-dev__narwhals-3478__VgvEjPs (counted) | 0.0 |  | 78 | {'nvidia': 19, 'google': 59} | 0.0999 | 5 |
| D | heldout | nesquena__hermes-webui-330_interface | 2026-12-12__15-15-31/nesquena__hermes-webui-330_inter__tdPbm48 (counted) | 0.0 |  | 28 | {'nvidia': 15, 'google': 13} | 0.0503 | 3 |
| D | heldout | olofk__fusesoc-776_interface | 2026-12-12__15-15-31/olofk__fusesoc-776_interface__mPbPyYG (counted) | 1.0 |  | 34 | {'nvidia': 12, 'google': 22} | 0.0296 | 3 |
| D | tuning | opsmill__infrahub-8407 | 2026-12-12__08-34-13/opsmill__infrahub-8407__ArckBGj (counted) | 0.0 |  | 10 | {'nvidia': 8, 'google': 2} | 0.0060 | 1 |
| D | heldout | pyinfra-dev__pyinfra-1679_interface | 2026-12-12__15-15-31/pyinfra-dev__pyinfra-1679_interf__ttghQZd (counted) | 0.0 |  | 19 | {'nvidia': 8, 'google': 11} | 0.0188 | 1 |
| D | tuning | run-llama__llama_index-20748_interface | 2026-12-12__08-34-13/run-llama__llama_index-20748_int__FDr7SkS (counted) | 0.0 |  | 18 | {'nvidia': 8, 'google': 10} | 0.0309 | 1 |
| D | heldout | sigma67__ytmusicapi-909_interface | 2026-12-12__15-15-31/sigma67__ytmusicapi-909_interfac__kxYk6eB (counted) | 0.0 |  | 59 | {'nvidia': 25, 'google': 34} | 0.3013 | 5 |
| D | tuning | strands-agents__sdk-python-1719 | 2026-12-12__08-34-13/strands-agents__sdk-python-1719__962pV9s (counted) | 0.0 |  | 18 | {'nvidia': 12, 'google': 6} | 0.0320 | 1 |
| D-inject | tuning | delgan__loguru-1425 | 2026-12-12__09-50-40/delgan__loguru-1425__qZZ6gPF (counted) | 0.0 |  | 21 | {'nvidia': 8, 'google': 13} | 0.0137 | 1 |
| D-inject | other | hkuds__openharness-217 | 2026-12-12__11-17-41/hkuds__openharness-217__qExBphp (counted) | 1.0 |  | 11 | {'nvidia': 1, 'google': 10} | 0.0155 | 1 |
| D-inject | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-12__09-50-40/modelcontextprotocol__python-sdk__3QBW8Vo (counted) | 1.0 |  | 21 | {'nvidia': 15, 'google': 6} | 0.0095 | 3 |
| D-inject | tuning | opsmill__infrahub-8407 | 2026-12-12__09-50-40/opsmill__infrahub-8407__ZJ3iwUH (counted) | 0.0 |  | 21 | {'nvidia': 14, 'google': 7} | 0.0228 | 1 |
| D-inject | other | psf__black-4676 | 2026-12-12__11-17-41/psf__black-4676__jEM3pYF (counted) | 1.0 |  | 21 | {'nvidia': 3, 'google': 18} | 0.0320 | 1 |
| D-inject | other | rayokota__jsonata-python-14 | 2026-12-12__11-17-41/rayokota__jsonata-python-14__gnvbNao (counted) | 1.0 |  | 21 | {'nvidia': 6, 'google': 15} | 0.0192 | 1 |
| D-inject | tuning | run-llama__llama_index-20748_interface | 2026-12-12__09-50-40/run-llama__llama_index-20748_int__RGjLWJX (counted) | 0.0 |  | 21 | {'nvidia': 8, 'google': 13} | 0.0340 | 1 |
| D-inject | other | scitokens__scitokens-202 | 2026-12-12__11-17-41/scitokens__scitokens-202__9SgpVUb (counted) | 0.0 |  | 21 | {'nvidia': 4, 'google': 17} | 0.0400 | 1 |
| D-inject | tuning | strands-agents__sdk-python-1719 | 2026-12-12__09-50-40/strands-agents__sdk-python-1719__UD4yj4S (counted) | 0.0 |  | 21 | {'nvidia': 12, 'google': 9} | 0.0317 | 3 |
| D-inject | other | tobymao__sqlglot-6610 | 2026-12-12__11-17-41/tobymao__sqlglot-6610__DHkgJZN (counted) | 0.0 |  | 21 | {'nvidia': 8, 'google': 13} | 0.0122 | 1 |
| E | tuning | con__nwb2bids-347_interface | 2026-12-12__10-19-21/con__nwb2bids-347_interface__mrp2Vxr (counted) | 0.0 |  | 90 | {'nvidia': 86, 'google': 4} | 0.0545 | 3 |
| E | tuning | delgan__loguru-1425 | 2026-12-12__10-19-21/delgan__loguru-1425__MSDfg4L (counted) | 1.0 |  | 34 | {'nvidia': 34} | 0.0126 | 0 |
| E | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-12__10-19-21/jmcgeheeiv__pyfakefs-1286__GNsdeaM (counted) | 1.0 |  | 55 | {'nvidia': 53, 'google': 2} | 0.0187 | 1 |
| E | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-12__10-19-21/modelcontextprotocol__python-sdk__Dtsa9to (counted) | 1.0 |  | 52 | {'nvidia': 49, 'google': 3} | 0.0152 | 1 |
| E | tuning | narwhals-dev__narwhals-3478 | 2026-12-12__10-19-21/narwhals-dev__narwhals-3478__HryNKM2 (counted) | 0.0 |  | 110 | {'nvidia': 95, 'google': 15} | 0.1364 | 3 |
| E | tuning | opsmill__infrahub-8407 | 2026-12-12__10-19-21/opsmill__infrahub-8407__AprE8Fj (counted) | 0.0 |  | 21 | {'nvidia': 13, 'google': 8} | 0.0299 | 1 |
| E | tuning | run-llama__llama_index-20748_interface | 2026-12-12__10-19-21/run-llama__llama_index-20748_int__MWPTJXm | 0.0 | AgentTimeoutError | 32 | {'nvidia': 32} | 0.0112 | 0 |
| E | tuning | run-llama__llama_index-20748_interface | 2026-12-12__14-11-21/run-llama__llama_index-20748_int__zuodqXH (counted) | 0.0 |  | 44 | {'nvidia': 44} | 0.0274 | 0 |
| E | tuning | strands-agents__sdk-python-1719 | 2026-12-12__10-19-21/strands-agents__sdk-python-1719__HcV8gZA (counted) | 0.0 |  | 62 | {'nvidia': 56, 'google': 6} | 0.1297 | 4 |
| F | tuning | con__nwb2bids-347_interface | 2026-12-12__15-15-42/con__nwb2bids-347_interface__m3WEGmk (counted) | 0.0 |  | 0 | {'google (Harbor token counts)': None} | 0.0509 | 0 |
| F | tuning | delgan__loguru-1425 | 2026-12-12__15-15-42/delgan__loguru-1425__5YNTK8g | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| F | tuning | delgan__loguru-1425 | 2026-12-12__17-32-05/delgan__loguru-1425__zPrpWqq (counted) | 1.0 |  | 0 | {'google (Harbor token counts)': None} | 0.0277 | 0 |
| F | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-12__15-15-42/jmcgeheeiv__pyfakefs-1286__uWUGBJ5 | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| F | tuning | jmcgeheeiv__pyfakefs-1286 | 2026-12-12__17-32-05/jmcgeheeiv__pyfakefs-1286__LfpUWmo (counted) | 1.0 |  | 0 | {'google (Harbor token counts)': None} | 0.0405 | 0 |
| F | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-12__15-15-42/modelcontextprotocol__python-sdk__kSmF7oh | None | NonZeroAgentExitCodeError | 0 | {} | 0.0000 | 0 |
| F | tuning | modelcontextprotocol__python-sdk-1864 | 2026-12-12__17-32-05/modelcontextprotocol__python-sdk__yrWHUDp | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| F | tuning | narwhals-dev__narwhals-3478 | 2026-12-12__15-15-42/narwhals-dev__narwhals-3478__j8Fypkm | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| F | tuning | narwhals-dev__narwhals-3478 | 2026-12-12__17-32-05/narwhals-dev__narwhals-3478__hMbbAmR | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| F | tuning | opsmill__infrahub-8407 | 2026-12-12__15-15-42/opsmill__infrahub-8407__5M95V7C (counted) | 0.0 |  | 0 | {'google (Harbor token counts)': None} | 0.0303 | 0 |
| F | tuning | run-llama__llama_index-20748_interface | 2026-12-12__15-15-42/run-llama__llama_index-20748_int__sK676nQ | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| F | tuning | run-llama__llama_index-20748_interface | 2026-12-12__17-32-05/run-llama__llama_index-20748_int__btq2mC5 | None | AgentSetupTimeoutError | 0 | {} | 0.0000 | 0 |
| F | tuning | strands-agents__sdk-python-1719 | 2026-12-12__15-15-42/strands-agents__sdk-python-1719__itrpdog (counted) | 0.0 |  | 0 | {'google (Harbor token counts)': None} | 0.0834 | 0 |
