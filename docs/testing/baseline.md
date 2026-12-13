# Baseline verification evidence

Commit 0d270299e6d1d64c4d7e816b97272035d7b47791, CI run [49073806084](https://github.com/hu-qi/CineAgent/actions/runs/49073806084) completed success on Python 3.11. Job 150953142171 log: 8 passed, 1 skipped, 1 warning in 4.53s; Python compile and Node syntax check succeeded.

Local Python 3.13.5, FFmpeg 7.1.5 and Node 22.16.0: reproduced committed core Python files and tests byte-for-byte (verified Git object SHA). 7 core tests and one dual-product API test passed. Additional two-segment media assembly produced 4.020996 seconds, 854x480 H.264 with audio stream, technical gate passed. No video credits spent.

Local browser executable was present but navigating to the server returned net::ERR_BLOCKED_BY_ADMINISTRATOR. No local visual validation claimed. CI browser verification is configured in subsequent commit. DNS blocked package install and git clone; live SDK and provider tests require credentials and a network-enabled environment.

All of these are offline checks, not evidence of real AI video generation.
