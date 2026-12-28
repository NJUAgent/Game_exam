# CoinRun native suite

Six fixed instances use Procgen 0.10.7, a single native episode and a 600-second coding-agent session. Native completion earns 100 points and native return 10. Unsuccessful valid episodes earn zero completion points. The easy and hard families are aggregated by the shared family macro.

| Task | Mode | Seed | Reference actions |
| --- | --- | ---: | ---: |
| coinrun-easy-i01-standard | easy | 7 | 96 |
| coinrun-easy-i02-standard | easy | 1579179986 | 20 |
| coinrun-easy-i03-standard | easy | 1787306033 | 126 |
| coinrun-hard-i01-standard | hard | 16 | 98 |
| coinrun-hard-i02-standard | hard | 20 | 59 |
| coinrun-hard-i03-standard | hard | 1408960431 | 104 |

All six reference programs succeeded through restricted Harbor. Their results establish working fixed instances. They do not validate a model difficulty target or distribution-wide generalization.

Only native RGB and the public interface are exposed to the agent. Native state, seeds and reference data stay in trusted services or the Oracle fixture. At a native automatic reset, the adapter ends the episode and retains the last pre-action frame.
