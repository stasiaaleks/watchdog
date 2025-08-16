# Server Health Watchdog

This is a simple script that checks the health of the server and sends an email if any services are unhealthy.
Requires minimum dependencies.

## Setup

0. Prerequisites:

- Python 3.10+
- SMTP server credentials
- Linux machine (currently implemented for and tested on Ubuntu 22.04)

1. Create config file:

```bash
cp health-check-config.sample.json health-check-config.json
```

2. Set up the configuration:
# TBD

3. Run the script:

```bash
./watchdog.sh
```
