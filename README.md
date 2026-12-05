# dé EV Charger (local)

A deliberately small Home Assistant integration for the dé / Depow single-phase
EV charger (Tuya product `gxrtu5vljdthtd3g`), talking to it over the local
network with [tinytuya](https://github.com/jasonacox/tinytuya).

It reads the charger and lets you set its own schedule, start/stop a charge and
change the current. It makes no decisions of its own: no surplus, tariff,
off-peak or session-cost logic. Automations decide; this integration only
executes.

## Why

The charger beeps on every command it receives, even when the value does not
change. This integration:

- **never writes while polling** - reads are silent;
- **drops a write that matches the current value**, so an automation that
  re-asserts the same state does not make it beep.

## Entities

| Entity | Type | Notes |
| --- | --- | --- |
| Status | sensor (enum) | sleep, idle, plugged_in, charging, waiting, fault, paused, charged |
| Power, Current, Voltage | sensor | L1; current and power read 0 when not charging |
| Temperature | sensor | |
| Session energy / duration | sensor | running session |
| Last session energy / duration | sensor | last completed session |
| Raw state, Alarm | sensor (diagnostic) | firmware strings |
| Charging session | switch | DP 140 start/stop |
| Scheduled charging | switch | DP 151: on = only charge between start and end |
| Schedule start / end time | time | DP 151 window |
| Current setpoint | number | DP 150, 1 A steps up to the charger's maximum (DP 152) |

## Setup

Install through HACS / the Marketplace as a custom repository, restart, then add
**dé EV Charger (local)**. You need the charger's IP, device ID and local key.
Protocol version can be left on *Detect automatically*.

The local key changes whenever the charger is removed and re-paired in the
Smart Life app; use **Reconfigure** to enter the new one.

The charger accepts one local connection at a time. The connection is opened and
closed per read, so the Smart Life app can still connect between polls.

## Example: only charge in P3

```yaml
triggers:
  - trigger: state
    entity_id: sensor.spain_energy_prices_energy_period
actions:
  - if:
      - condition: state
        entity_id: sensor.spain_energy_prices_energy_period
        state: P3
    then:
      - action: switch.turn_off
        target:
          entity_id: switch.ev_charger_scheduled_charging
    else:
      - action: switch.turn_on
        target:
          entity_id: switch.ev_charger_scheduled_charging
```

With the schedule window set to 00:00-08:00, "on" holds charging until the next
night and "off" lets it charge straight away.

## Credits

The dé logo in `brand/` belongs to Depow / dé and is used only to identify the
device in Home Assistant (served locally since HA 2026.3).


DP map and decoding are taken from
[lachand/EV_charger](https://github.com/lachand/EV_charger) (MIT), which does a
lot more. Use that one if you want solar surplus or tariff regulation.

## Tests

```sh
uv run --with pytest pytest -q
```
