# Diesel1 — VEVOR CY-29 ESPHome Integration

<table align="center">
  <tr>
    <th>Original CY-29 Controller</th>
    <th>Diesel1 Home Assistant Card</th>
  </tr>
  <tr>
    <td align="center">
      <img src="images/cy29-standby.jpg" width="350">
    </td>
    <td align="center">
      <img src="images/diesel1-standby.png" width="350">
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <strong>Standby Mode</strong>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="images/cy29-running.jpg" width="350">
    </td>
    <td align="center">
      <img src="images/diesel1-running.png" width="350">
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <strong>Operating at Heating Level 2</strong>
    </td>
  </tr>
</table>

## Introduction

Diesel1 is an independent, reverse-engineered ESPHome integration for a VEVOR 8kW diesel air heater equipped with a CY-29 digital controller.

The project originated from a practical requirement: reliable, unattended freeze protection for a greenhouse in central Georgia, USA. The factory controller's temperature control capabilities were not suitable for maintaining the relatively low temperatures required for greenhouse freeze protection.

Rather than replace the factory controller, this project adds an ESP32-based interface that communicates directly with the heater while retaining the original controller and its native safety mechanisms.

## Project Objectives

- Integrate the diesel heater with Home Assistant through ESPHome.
- Retain full functionality of the original CY-29 controller.
- Provide remote control of heater power and all six heating levels.
- Decode heater operating status and individual component activity.
- Support reliable unattended operation.
- Recover automatically from communication and power interruptions.
- Preserve battery-backed operation during utility power outages.
- Ultimately provide autonomous temperature control independent of Home Assistant and Wi-Fi availability.

## Compatibility

The implementation has been developed and tested using the following equipment:

- VEVOR 8kW diesel air heater
- CY-29 digital controller
- 12V battery-backed power supply
- ESP32-WROOM-32 development board
- ESPHome
- Home Assistant

VEVOR manufactures and distributes diesel heaters using several different communication protocols. Compatibility with other heater models and controllers has not been established.

## Current Capabilities

### Heater Control

- Remote startup and shutdown
- Heating level adjustment from HL1 through HL6
- State-aware command eligibility
- Automatic recovery of command availability
- Temperature-based control through Home Assistant automations

### Monitoring

- Raw hexadecimal heater status
- Operating phase
- Heating level
- Battery voltage indication during standby
- Fan activity
- Fuel pump activity
- Glow plug activity
- Communication health
- Command eligibility and diagnostic information
- Independent DS18B20 ambient temperature monitoring (v1.1 development only; not included in the v1.0 firmware release)

### User Interface

The Home Assistant dashboard provides a virtual representation of the CY-29 controller, including its main display, component activity icons and manual controls.

The ESPHome web interface provides an additional means of monitoring and controlling the heater over the local network.

## Communication Protocol

The CY-29 uses a proprietary single-wire, pulse-width encoded communication protocol rather than conventional asynchronous serial communication.

Through observation, experimentation and reverse engineering, the project has identified the following controller commands:

| Command | Hexadecimal |
| --- | --- |
| POWER | 0xB2 |
| UP | 0xB3 |
| DOWN | 0xB4 |
| Status request | 0xB6 |

Representative heater status words include:

| Status | Interpretation |
| --- | --- |
| 0x200C | Standby, approximately 12V |
| 0x2040 | Initial startup at HL1 |
| 0x2C40 | Normal operation at HL1 |
| 0x2C41 | Normal operation at HL2 |
| 0x2C45 | Normal operation at HL6 |
| 0x2CC0 | Shutdown/cooldown phase |

The middle two hexadecimal digits contain information associated with individual heater components and operating phases. Preliminary bit-level decoding has enabled replication of the factory controller's component activity icons within Home Assistant.

Detailed protocol documentation, including confirmed observations and provisional interpretations, is available in [Protocol documentation](docs/protocol.md).

## Hardware Interface

<p align="center">
  <img src="images/diesel1-hardware.jpg" width="450">
  <br>
  <strong>Diesel1 – Operational As-Built Prototype</strong>
</p>

The hardware interface uses an ESP32 and a discrete transistor-based circuit to receive and transmit signals on the heater communication bus.

The ESP32 is powered from the heater's existing 5V supply, allowing the interface to operate from the same battery-backed power source as the heater.

The hardware uses the following GPIO assignments. GPIO18 is used only by the v1.1 development firmware:

| GPIO | Function |
| --- | --- |
| GPIO16 | Heater communication receive |
| GPIO17 | Heater communication transmit |
| GPIO18 | DS18B20 temperature sensor |

See the [hardware documentation](docs/hardware.md) and [accepted schematic (PDF)](hardware/Diesel1-v1.1-as-built.pdf). The as-built schematic includes the v1.1 temperature sensor circuit; the published v1.0 firmware does not. Native KiCad ERC was completed on December 4, 2026, with zero errors and zero warnings.

## Reliability and Safety

Reliability is a primary design objective because the heater operates unattended and protects temperature-sensitive plants from freezing.

The implementation incorporates:

- State-aware command handling
- Communication validation
- Transmission timing safeguards
- Automatic recovery from transient communication failures
- Automatic restoration of control availability
- Preservation of native heater safety mechanisms

The project does not replace or bypass the heater's internal combustion management or protective shutdown functions.

In the greenhouse installation, an independently controlled electric heater provides backup heating, with additional low-temperature notifications and an emergency heating option.

## Operational Testing

The system has demonstrated:

- Successful remote heater operation
- Automatic temperature-triggered startup
- Automatic temperature-triggered shutdown
- Automatic heating-level reduction (DOWN); automatic UP remains pending operational validation
- Automatic restoration of manual controls following startup and cooldown
- Recovery following ESP32 power interruptions
- Successful over-the-air firmware updates
- Twelve hours of continuous HL1 operation using battery power alone

Testing continues under normal greenhouse operating conditions.

## Project Status

Development began in 2026.

### Version 1.0

- Hardware communication interface
- Protocol decoding
- Remote heater control
- Reliability and automatic recovery improvements
- Home Assistant dashboard integration
- Temperature-based heating automations

### Version 1.1 — Current Development

- DS18B20 temperature sensor integration
- Independent ambient temperature monitoring
- Sensor accuracy and operational validation

### Version 1.2 — Planned

- Autonomous local temperature control
- Configurable temperature thresholds
- Configurable heating level adjustment intervals
- Operation independent of Home Assistant and Wi-Fi availability

### Outstanding Research

- Further heater fault and error code decoding (E-04, fuel pump disconnected, confirmed as `0x3003`; other mappings remain provisional)
- Early fault notifications
- Additional protocol command identification
- Compatibility with related heater controllers

## Documentation and Source

- [Communication protocol](docs/protocol.md)
- [Hardware documentation](docs/hardware.md)
- [Development history](docs/development.md)
- [Testing and validation](docs/testing.md)
- [ESPHome firmware and setup](esphome/README.md)
- [Home Assistant configuration](home-assistant/README.md)
- [Hardware package and KiCad files](hardware/README.md)
- [Publication review](PUBLICATION-REVIEW.md)

## Development Approach

Diesel1 was developed through a collaborative engineering process combining physical hardware experimentation, protocol analysis, software development and operational testing.

AI-assisted development tools were used extensively for technical analysis, software implementation, project management and documentation. Hardware construction, physical observations, operational testing and final engineering decisions were performed or supervised by the project owner.

## Disclaimer

This is an independent experimental project and is not affiliated with, endorsed by or supported by VEVOR.

Modifying or interfacing with combustion heating equipment involves electrical, fire and carbon monoxide hazards. Users are responsible for ensuring safe installation, adequate ventilation, proper exhaust routing and compliance with applicable manufacturer instructions and safety requirements.

The project should not be considered a substitute for the heater's native safety mechanisms or independent backup protection.

## License and Attribution

Original Diesel1 project material is released under the [MIT License](LICENSE).

Diesel1 utilizes ESPHome, ESP-IDF and other upstream software components. These dependencies retain their respective licenses and copyright notices.

The initial release provides source code and configuration files rather than compiled firmware binaries.

The dashboard SVG graphics were created specifically for Diesel1 using a photograph of the project owner's physical CY-29 controller as a visual reference. Any underlying manufacturer-owned artwork and trademarks remain the property of their respective rights holders and are not licensed under the project's MIT License.

Diesel1 is an independent reverse-engineering and integration project. It is not affiliated with, sponsored by or endorsed by VEVOR.
