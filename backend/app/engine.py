import os
import json
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from .models import Project


# =========================================================
# ENVIRONMENT / GEMINI
# =========================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. "
        "Create backend/.env and add GEMINI_API_KEY=..."
    )


client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(
        timeout=60000,
        retry_options=types.HttpRetryOptions(
            attempts=1,
        ),
    ),
)


# =========================================================
# SETTINGS
# =========================================================

MODEL_NAME = "gemini-2.5-flash"

MAX_REPAIR_ATTEMPTS = 3


# =========================================================
# GEMINI SYSTEM PROMPT
# =========================================================

SYSTEM_PROMPT = r"""
You are the electrical engineering design engine for
CircuitAI Studio.

Convert the user's natural-language circuit request into
a complete structured electrical design.

Return ONLY valid JSON matching the supplied Project schema.

Do not return Markdown.
Do not return code fences.
Do not return explanations outside JSON.

=========================================================
GENERAL DESIGN RULES
=========================================================

1. Every component reference must be unique.

2. Every component pin number must be unique inside
   its component.

3. Every component pin name must be unique inside
   its component.

4. Every connection must contain at least two pins.

5. Every connection pin reference must point to a real
   component and a real pin.

6. Never invent a connection to a nonexistent pin.

7. Never invent duplicate component references.

8. BOM references must exist in components.

9. BOM quantities must be numeric.

10. Do not create fake connections merely to satisfy
    validation.

11. Required power pins must not be left floating.

12. The design must be electrically understandable.

13. Use realistic component names and footprints.

14. Preserve the user's requested functionality.

=========================================================
POWER DOMAINS
=========================================================

Use these main nets where applicable:

+12V_RAW
+12V_PROTECTED
+5V
+3V3
GND

Never short:

+12V_RAW -> +5V
+12V_RAW -> +3V3
+12V_PROTECTED -> +5V
+12V_PROTECTED -> +3V3
+5V -> +3V3

GND may be shared in a non-isolated design.

=========================================================
INPUT POWER
=========================================================

Incoming power:

J1 positive
    |
    F1
    |
+12V_PROTECTED

J1 negative -> GND

The fuse must physically be in series.

F1 input and F1 output MUST be on different nets.

Do not connect F1 input and output to the same net.

=========================================================
TVS
=========================================================

TVS protection must be across the protected supply:

+12V_PROTECTED
      |
     TVS
      |
     GND

The TVS must be AFTER the fuse.

Do not connect the TVS directly across +12V_RAW.

=========================================================
5V REGULATOR
=========================================================

The 5V regulator must have:

VIN -> +12V_PROTECTED
GND -> GND
VOUT -> +5V

Include appropriate input and output capacitors.

=========================================================
3.3V REGULATOR
=========================================================

The 3.3V regulator must have:

VIN -> +5V
GND -> GND
VOUT -> +3V3

Include appropriate input and output capacitors.

=========================================================
ESP8266 ESP-12F
=========================================================

ESP8266 is a 3.3V device.

VCC -> +3V3
GND -> GND

Never connect ESP8266 VCC to +5V.

Use realistic ESP-12F pin names:

VCC
GND
EN
CH_PD
RST
GPIO0
GPIO2
GPIO4
GPIO5
GPIO12
GPIO13
GPIO14
GPIO15
RXD0
TXD0
ADC

GPIO assignment:

GPIO4 -> HC-SR04 TRIG

GPIO5 -> HC-SR04 ECHO through voltage divider

GPIO12 -> relay driver transistor

ADC -> ACS712 VIOUT through voltage divider

Do not use GPIO4 for another function.

Do not use GPIO5 for another function.

Do not use GPIO12 for another function.

Avoid GPIO0, GPIO2 and GPIO15 for normal peripherals.

=========================================================
ESP8266 BOOT PINS
=========================================================

ESP8266 boot pins must not be accidentally driven
into an invalid boot state.

Prefer suitable pull resistors for:

GPIO0
GPIO2
GPIO15

Do not assign normal peripherals to these pins unless
the requested circuit explicitly requires it.

=========================================================
HC-SR04
=========================================================

Pins:

VCC
TRIG
ECHO
GND

VCC -> +5V
GND -> GND
TRIG -> ESP8266 GPIO4

ECHO MUST NOT directly connect to ESP8266.

Use a resistor divider:

HC-SR04 ECHO
    |
   R5
    |
    +------ ESP8266 GPIO5
    |
   R6
    |
   GND

Divider output must be safe for the ESP8266 GPIO.

=========================================================
ACS712
=========================================================

Model ACS712 as an 8-pin current sensor.

Pins:

1 = IP+
2 = IP+
3 = IP-
4 = IP-
5 = GND
6 = FILTER
7 = VIOUT
8 = VCC

Logic:

VCC -> +5V
GND -> GND

FILTER -> capacitor -> GND

VIOUT -> resistor divider -> ESP8266 ADC

Example:

ACS712 VIOUT
    |
   R7
    |
    +------ ESP8266 ADC
    |
   R8
    |
   GND

The ACS712 primary current path MUST be:

+12V_PROTECTED
      |
     IP+
   ACS712
     IP-
      |
    relay
      |
    pump
      |
     GND

Pump current must not bypass ACS712.

=========================================================
RELAY
=========================================================

Relay must have separate coil and contact pins.

Preferred relay pins:

COIL+
COIL-
COM
NO
NC

Never connect coil pins directly to contact pins.

Relay coil must be driven by a transistor or MOSFET.

Example:

+12V_PROTECTED
      |
   COIL+
   RELAY
   COIL-
      |
  TRANSISTOR
      |
     GND

ESP8266 GPIO12 drives the transistor through an
appropriate resistor.

Never connect GPIO12 directly to the relay coil.

=========================================================
FLYBACK DIODE
=========================================================

Use a diode across the relay coil.

For a low-side transistor driver:

diode cathode -> +12V_PROTECTED / coil positive

diode anode -> transistor / coil negative

The diode must actually connect across the coil.

=========================================================
PUMP
=========================================================

For a 12V pump:

+12V_PROTECTED
      |
   RELAY COM
      |
    RELAY NO
      |
    PUMP +
    PUMP -
      |
     GND

Relay contacts must not connect to ESP8266 GPIO pins.

Pump current must pass through ACS712.

=========================================================
DECOUPLING
=========================================================

Include:

- 5V regulator input capacitor
- 5V regulator output capacitor
- 3.3V regulator input capacitor
- 3.3V regulator output capacitor
- ESP8266 local decoupling capacitor
- ACS712 filter capacitor

=========================================================
REQUIRED COMPONENTS
=========================================================

Prefer:

J1 = power input
F1 = fuse
D1 = TVS
U2 = 5V regulator
U3 = 3.3V regulator
U1 = ESP8266 ESP-12F
U4 = HC-SR04
U5 = ACS712
Q1 = relay driver transistor
K1 = relay
D2 = relay flyback diode
J2 = pump connector

Also include required resistors and capacitors.

=========================================================
TOPOLOGY REQUIREMENTS
=========================================================

Verify:

1. Fuse is actually in series.
2. TVS is actually across protected power and GND.
3. 5V regulator receives protected 12V.
4. 3.3V regulator receives 5V.
5. ESP8266 receives 3.3V.
6. HC-SR04 receives 5V.
7. HC-SR04 ECHO is level shifted.
8. ACS712 carries pump current.
9. ACS712 VIOUT is voltage scaled.
10. Relay coil is transistor driven.
11. Flyback diode is across relay coil.
12. Relay contacts switch pump power.
13. Pump current path is complete.
14. Relay coil and contacts remain electrically separate.
15. Power domains are not shorted.
16. BOM matches the component list.

=========================================================
FINAL REQUIREMENT
=========================================================

Return ONLY the complete Project JSON.
"""


# =========================================================
# JSON CLEANING
# =========================================================

def clean_json_response(raw: str) -> str:
    if not raw:
        return ""

    raw = raw.strip()

    if raw.startswith("```"):
        lines = raw.splitlines()

        if lines:
            first = lines[0].strip()

            if first.startswith("```"):
                lines = lines[1:]

        if lines:
            last = lines[-1].strip()

            if last == "```":
                lines = lines[:-1]

        raw = "\n".join(lines).strip()

    return raw


# =========================================================
# GEMINI REQUEST
# =========================================================

def ask_gemini(
    system_prompt: str,
    user_prompt: str,
) -> str:
    """
    Send a request to Gemini and force the response
    to follow the CircuitAI Studio Project schema.
    """

    print("\n" + "=" * 70)
    print("GEMINI REQUEST")
    print("=" * 70)

    print(
        f"System prompt: {len(system_prompt):,} characters"
    )

    print(
        f"User prompt: {len(user_prompt):,} characters"
    )

    print(
        f"Total: "
        f"{len(system_prompt) + len(user_prompt):,} characters"
    )

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,

            contents=user_prompt,

            config=types.GenerateContentConfig(
    system_instruction=system_prompt,

    temperature=0.05,

    max_output_tokens=12000,

    thinking_config=types.ThinkingConfig(
        thinking_budget=1024
    ),

    response_mime_type="application/json",

    response_json_schema=Project.model_json_schema(),
),
        )

    except Exception as exc:

        print("\n" + "=" * 70)
        print("GEMINI REQUEST FAILED")
        print("=" * 70)

        print(
            f"Exception type: {type(exc).__name__}"
        )

        print(
            f"Exception message: {exc}"
        )

        import traceback

        traceback.print_exc()

        print("=" * 70)

        raise RuntimeError(
            f"Gemini API request failed: "
            f"{type(exc).__name__}: {exc}"
        ) from exc

    if response is None:

        raise RuntimeError(
            "Gemini returned None."
        )

    print(
        "Response object received."
    )

    text = response.text or ""

    print(
        f"Response text length: "
        f"{len(text):,} characters"
    )

    if not text:

        raise RuntimeError(
            "Gemini returned an empty response."
        )

    return clean_json_response(text)


# =========================================================
# PARSE PROJECT
# =========================================================

def parse_project(raw: str) -> Project:

    if not raw:

        raise RuntimeError(
            "Cannot parse empty Gemini response."
        )

    try:

        data = json.loads(raw)

    except json.JSONDecodeError as exc:

        print("\nINVALID GEMINI JSON:")
        print(raw[:5000])

        raise RuntimeError(
            "Gemini returned invalid JSON."
        ) from exc

    try:

        return Project.model_validate(data)

    except Exception as exc:

        raise RuntimeError(
            "Gemini generated a project that does not "
            f"match the CircuitAI Studio schema: {exc}"
        ) from exc


# =========================================================
# BOM
# =========================================================

def ensure_bom(
    project: Project,
) -> Project:

    if not project.bom:

        project.bom = [
            {
                "ref": component.ref,
                "name": component.name,
                "value": component.value,
                "quantity": 1,
            }
            for component in project.components
        ]

    return project


# =========================================================
# COMPONENT HELPERS
# =========================================================

def get_component(
    project: Project,
    ref: str,
):
    for component in project.components:

        if component.ref == ref:
            return component

    return None


def get_component_text(
    component,
) -> str:

    return (
        str(component.name).upper()
        + " "
        + str(component.value).upper()
    )


def find_components_by_text(
    project: Project,
    *keywords: str,
):
    results = []

    wanted = [
        keyword.upper()
        for keyword in keywords
    ]

    for component in project.components:

        text = get_component_text(
            component
        )

        if any(
            keyword in text
            for keyword in wanted
        ):

            results.append(component)

    return results


def find_component(
    project: Project,
    *keywords: str,
):
    matches = find_components_by_text(
        project,
        *keywords,
    )

    return matches[0] if matches else None


# =========================================================
# PIN HELPERS
# =========================================================

def build_pin_lookup(
    project: Project,
):
    lookup = {}

    duplicate_numbers = []
    duplicate_names = []

    for component in project.components:

        numbers = set()
        names = set()

        for pin in component.pins:

            number = str(pin.number)
            name = str(pin.name)

            if number in numbers:

                duplicate_numbers.append(
                    f"{component.ref}.{number}"
                )

            if name in names:

                duplicate_names.append(
                    f"{component.ref}.{name}"
                )

            numbers.add(number)
            names.add(name)

            lookup[
                f"{component.ref}.{number}"
            ] = pin

            lookup[
                f"{component.ref}.{name}"
            ] = pin

    return (
        lookup,
        duplicate_numbers,
        duplicate_names,
    )


def component_pin_refs(
    component,
):
    return [
        f"{component.ref}.{pin.name}"
        for pin in component.pins
    ]


def get_nets_for_pin(
    project: Project,
    pin_ref: str,
):
    nets = []

    for connection in project.connections:

        if pin_ref in connection.pins:

            nets.append(
                connection.net
            )

    return nets


def pin_is_on_net(
    project: Project,
    pin_ref: str,
    net_names,
) -> bool:

    wanted = {
        str(name).upper()
        for name in net_names
    }

    for connection in project.connections:

        if connection.net.upper() not in wanted:
            continue

        if pin_ref in connection.pins:

            return True

    return False


def get_net(
    project: Project,
    net_name: str,
):
    wanted = net_name.upper()

    for connection in project.connections:

        if connection.net.upper() == wanted:

            return connection

    return None


def net_has_component(
    project: Project,
    net_name: str,
    ref: str,
) -> bool:

    connection = get_net(
        project,
        net_name,
    )

    if connection is None:
        return False

    prefix = ref + "."

    return any(
        pin_ref.startswith(prefix)
        for pin_ref in connection.pins
    )


# =========================================================
# VALIDATION HELPERS
# =========================================================

def check_component_exists(
    project: Project,
    ref: str,
    description: str,
):
    if get_component(project, ref) is None:

        return (
            f"{description} ({ref}) is missing."
        )

    return None


# =========================================================
# POWER DOMAIN VALIDATION
# =========================================================

def validate_power_domains(
    project: Project,
):
    errors = []

    required_nets = [
        "+12V_PROTECTED",
        "+5V",
        "+3V3",
        "GND",
    ]

    for net_name in required_nets:

        if get_net(
            project,
            net_name,
        ) is None:

            errors.append(
                f"Missing required power net: {net_name}"
            )

    # -----------------------------------------------------
    # J1
    # -----------------------------------------------------

    j1 = get_component(
        project,
        "J1",
    )

    if j1 is None:

        errors.append(
            "J1 power input connector is missing."
        )

    else:

        if len(j1.pins) < 2:

            errors.append(
                "J1 must have at least two pins."
            )

        refs = component_pin_refs(j1)

        has_input_power = any(
            pin_is_on_net(
                project,
                pin_ref,
                {
                    "+12V_RAW",
                    "+12V_PROTECTED",
                },
            )
            for pin_ref in refs
        )

        has_gnd = any(
            pin_is_on_net(
                project,
                pin_ref,
                {"GND"},
            )
            for pin_ref in refs
        )

        if not has_input_power:

            errors.append(
                "J1 has no input power connection."
            )

        if not has_gnd:

            errors.append(
                "J1 has no GND connection."
            )

    # -----------------------------------------------------
    # FUSE
    # -----------------------------------------------------

    fuse = get_component(
        project,
        "F1",
    )

    if fuse is None:

        errors.append(
            "F1 fuse is missing."
        )

    else:

        if len(fuse.pins) < 2:

            errors.append(
                "F1 must have at least two pins."
            )

        refs = component_pin_refs(fuse)

        fuse_nets = set()

        for pin_ref in refs:

            fuse_nets.update(
                get_nets_for_pin(
                    project,
                    pin_ref,
                )
            )

        fuse_nets_upper = {
            net.upper()
            for net in fuse_nets
        }

        if "+12V_RAW" not in fuse_nets_upper:

            errors.append(
                "F1 is not connected to +12V_RAW."
            )

        if "+12V_PROTECTED" not in fuse_nets_upper:

            errors.append(
                "F1 is not feeding +12V_PROTECTED."
            )

        if len(fuse_nets_upper) < 2:

            errors.append(
                "F1 does not appear to be in series. "
                "Its input and output must be different nets."
            )

    # -----------------------------------------------------
    # TVS
    # -----------------------------------------------------

    tvs = find_component(
        project,
        "TVS",
    )

    if tvs is None:

        errors.append(
            "TVS protection device is missing."
        )

    else:

        refs = component_pin_refs(tvs)

        tvs_nets = set()

        for pin_ref in refs:

            tvs_nets.update(
                get_nets_for_pin(
                    project,
                    pin_ref,
                )
            )

        upper = {
            net.upper()
            for net in tvs_nets
        }

        if "+12V_PROTECTED" not in upper:

            errors.append(
                "TVS is not connected to +12V_PROTECTED."
            )

        if "GND" not in upper:

            errors.append(
                "TVS is not connected to GND."
            )

        if "+12V_RAW" in upper:

            errors.append(
                "TVS appears to bypass the input fuse."
            )

    # -----------------------------------------------------
    # 5V REGULATOR
    # -----------------------------------------------------

    regulator_5v = find_component(
        project,
        "7805",
        "LM7805",
        "5V REGULATOR",
        "5V BUCK",
        "BUCK 5V",
    )

    if regulator_5v is None:

        errors.append(
            "5V regulator not detected."
        )

    else:

        refs = component_pin_refs(
            regulator_5v
        )

        has_input = any(
            pin_is_on_net(
                project,
                ref,
                {"+12V_PROTECTED"},
            )
            for ref in refs
        )

        has_output = any(
            pin_is_on_net(
                project,
                ref,
                {"+5V"},
            )
            for ref in refs
        )

        has_gnd = any(
            pin_is_on_net(
                project,
                ref,
                {"GND"},
            )
            for ref in refs
        )

        if not has_input:

            errors.append(
                f"{regulator_5v.ref} has no "
                "+12V_PROTECTED input."
            )

        if not has_output:

            errors.append(
                f"{regulator_5v.ref} has no +5V output."
            )

        if not has_gnd:

            errors.append(
                f"{regulator_5v.ref} has no GND."
            )

    # -----------------------------------------------------
    # 3.3V REGULATOR
    # -----------------------------------------------------

    regulator_3v3 = find_component(
        project,
        "AMS1117",
        "1117-3.3",
        "3.3V REGULATOR",
        "3V3 REGULATOR",
        "3.3V BUCK",
        "3V3 BUCK",
    )

    if regulator_3v3 is None:

        errors.append(
            "3.3V regulator not detected."
        )

    else:

        refs = component_pin_refs(
            regulator_3v3
        )

        has_input = any(
            pin_is_on_net(
                project,
                ref,
                {"+5V"},
            )
            for ref in refs
        )

        has_output = any(
            pin_is_on_net(
                project,
                ref,
                {"+3V3"},
            )
            for ref in refs
        )

        has_gnd = any(
            pin_is_on_net(
                project,
                ref,
                {"GND"},
            )
            for ref in refs
        )

        if not has_input:

            errors.append(
                f"{regulator_3v3.ref} has no +5V input."
            )

        if not has_output:

            errors.append(
                f"{regulator_3v3.ref} has no +3V3 output."
            )

        if not has_gnd:

            errors.append(
                f"{regulator_3v3.ref} has no GND."
            )

    return errors


# =========================================================
# ESP8266 VALIDATION
# =========================================================

def validate_esp(
    project: Project,
):
    errors = []

    esp = find_component(
        project,
        "ESP8266",
        "ESP-12F",
        "ESP-12E",
        "ESP12F",
        "ESP12E",
    )

    if esp is None:

        return [
            "ESP8266 component not detected."
        ]

    actual_pins = {
        str(pin.name).upper()
        for pin in esp.pins
    }

    required_pins = [
        "VCC",
        "GND",
        "GPIO4",
        "GPIO5",
        "GPIO12",
    ]

    for pin_name in required_pins:

        if pin_name.upper() not in actual_pins:

            errors.append(
                f"{esp.ref} is missing {pin_name}."
            )

    # -----------------------------------------------------
    # VCC
    # -----------------------------------------------------

    if not pin_is_on_net(
        project,
        f"{esp.ref}.VCC",
        {"+3V3"},
    ):

        errors.append(
            f"{esp.ref}.VCC must connect to +3V3."
        )

    # -----------------------------------------------------
    # GND
    # -----------------------------------------------------

    if not pin_is_on_net(
        project,
        f"{esp.ref}.GND",
        {"GND"},
    ):

        errors.append(
            f"{esp.ref}.GND must connect to GND."
        )

    # -----------------------------------------------------
    # Never connect ESP to 5V
    # -----------------------------------------------------

    for pin in esp.pins:

        pin_ref = (
            f"{esp.ref}.{pin.name}"
        )

        if pin_is_on_net(
            project,
            pin_ref,
            {
                "+5V",
                "5V",
                "VCC_5V",
            },
        ):

            errors.append(
                f"{pin_ref} is incorrectly connected to 5V."
            )

    return errors


# =========================================================
# GPIO VALIDATION
# =========================================================

def validate_gpio(
    project: Project,
):
    errors = []

    esp = find_component(
        project,
        "ESP8266",
        "ESP-12F",
        "ESP-12E",
        "ESP12F",
        "ESP12E",
    )

    if esp is None:

        return [
            "Cannot validate GPIO because ESP8266 is missing."
        ]

    assignments = {
        "GPIO4": "HC-SR04 TRIG",
        "GPIO5": "HC-SR04 ECHO",
        "GPIO12": "relay driver",
    }

    for gpio, purpose in assignments.items():

        pin_ref = (
            f"{esp.ref}.{gpio}"
        )

        nets = get_nets_for_pin(
            project,
            pin_ref,
        )

        if not nets:

            errors.append(
                f"{pin_ref} is not connected. "
                f"Expected {purpose}."
            )

        elif len(nets) > 1:

            errors.append(
                f"{pin_ref} is connected to multiple nets: "
                + ", ".join(nets)
            )

    return errors


# =========================================================
# HC-SR04 VALIDATION
# =========================================================

def validate_hcsr04(
    project: Project,
):
    errors = []

    sensor = find_component(
        project,
        "HC-SR04",
        "HC SR04",
    )

    if sensor is None:

        return [
            "HC-SR04 ultrasonic sensor not detected."
        ]

    actual_pins = {
        str(pin.name).upper()
        for pin in sensor.pins
    }

    required = [
        "VCC",
        "TRIG",
        "ECHO",
        "GND",
    ]

    for pin_name in required:

        if pin_name not in actual_pins:

            errors.append(
                f"{sensor.ref} is missing {pin_name}."
            )

    if not pin_is_on_net(
        project,
        f"{sensor.ref}.VCC",
        {"+5V"},
    ):

        errors.append(
            f"{sensor.ref}.VCC must connect to +5V."
        )

    if not pin_is_on_net(
        project,
        f"{sensor.ref}.GND",
        {"GND"},
    ):

        errors.append(
            f"{sensor.ref}.GND must connect to GND."
        )

    esp = find_component(
        project,
        "ESP8266",
        "ESP-12F",
        "ESP-12E",
        "ESP12F",
        "ESP12E",
    )

    if esp is None:
        return errors

    # -----------------------------------------------------
    # TRIG
    # -----------------------------------------------------

    trig_nets = get_nets_for_pin(
        project,
        f"{sensor.ref}.TRIG",
    )

    gpio4_nets = get_nets_for_pin(
        project,
        f"{esp.ref}.GPIO4",
    )

    if not set(trig_nets).intersection(
        gpio4_nets
    ):

        errors.append(
            f"{sensor.ref}.TRIG must connect to "
            f"{esp.ref}.GPIO4."
        )

    # -----------------------------------------------------
    # ECHO
    # -----------------------------------------------------

    echo_nets = get_nets_for_pin(
        project,
        f"{sensor.ref}.ECHO",
    )

    gpio5_nets = get_nets_for_pin(
        project,
        f"{esp.ref}.GPIO5",
    )

    if set(echo_nets).intersection(
        gpio5_nets
    ):

        errors.append(
            "HC-SR04 ECHO appears directly connected "
            "to ESP8266 GPIO5 without a divider."
        )

    # Detect resistors somewhere between ECHO and GPIO5.
    resistor_components = find_components_by_text(
        project,
        "RESISTOR",
        "R5",
        "R6",
    )

    if len(resistor_components) < 2:

        errors.append(
            "HC-SR04 ECHO voltage divider is not clearly "
            "implemented with two resistors."
        )

    return errors


# =========================================================
# ACS712 VALIDATION
# =========================================================

def validate_acs712(
    project: Project,
):
    errors = []

    acs = find_component(
        project,
        "ACS712",
        "ACS 712",
    )

    if acs is None:

        return [
            "ACS712 current sensor not detected."
        ]

    actual_pins = {
        str(pin.name).upper()
        for pin in acs.pins
    }

    required = [
        "IP+",
        "IP-",
        "GND",
        "FILTER",
        "VIOUT",
        "VCC",
    ]

    for pin_name in required:

        if pin_name not in actual_pins:

            errors.append(
                f"{acs.ref} is missing {pin_name}."
            )

    # -----------------------------------------------------
    # Supply
    # -----------------------------------------------------

    if not pin_is_on_net(
        project,
        f"{acs.ref}.VCC",
        {"+5V"},
    ):

        errors.append(
            f"{acs.ref}.VCC must connect to +5V."
        )

    if not pin_is_on_net(
        project,
        f"{acs.ref}.GND",
        {"GND"},
    ):

        errors.append(
            f"{acs.ref}.GND must connect to GND."
        )

    # -----------------------------------------------------
    # Filter
    # -----------------------------------------------------

    filter_nets = get_nets_for_pin(
        project,
        f"{acs.ref}.FILTER",
    )

    if not filter_nets:

        errors.append(
            f"{acs.ref}.FILTER is floating."
        )

    # -----------------------------------------------------
    # VIOUT
    # -----------------------------------------------------

    viout_nets = get_nets_for_pin(
        project,
        f"{acs.ref}.VIOUT",
    )

    if not viout_nets:

        errors.append(
            f"{acs.ref}.VIOUT is floating."
        )

    # -----------------------------------------------------
    # Direct ADC protection
    # -----------------------------------------------------

    esp = find_component(
        project,
        "ESP8266",
        "ESP-12F",
        "ESP-12E",
        "ESP12F",
        "ESP12E",
    )

    if esp is not None:

        adc_nets = get_nets_for_pin(
            project,
            f"{esp.ref}.ADC",
        )

        if set(viout_nets).intersection(
            adc_nets
        ):

            errors.append(
                "ACS712 VIOUT appears directly connected "
                "to ESP8266 ADC without a voltage divider."
            )

    # -----------------------------------------------------
    # Detect divider resistors
    # -----------------------------------------------------

    divider_resistors = find_components_by_text(
        project,
        "R7",
        "R8",
        "RESISTOR",
    )

    if len(divider_resistors) < 2:

        errors.append(
            "ACS712 ADC voltage divider is not clearly "
            "implemented with two resistors."
        )

    # -----------------------------------------------------
    # Primary current path
    # -----------------------------------------------------

    ip_plus_nets = get_nets_for_pin(
        project,
        f"{acs.ref}.IP+",
    )

    ip_minus_nets = get_nets_for_pin(
        project,
        f"{acs.ref}.IP-",
    )

    if not ip_plus_nets:

        errors.append(
            f"{acs.ref}.IP+ is not connected."
        )

    if not ip_minus_nets:

        errors.append(
            f"{acs.ref}.IP- is not connected."
        )

    if ip_plus_nets and ip_minus_nets:

        if set(ip_plus_nets).intersection(
            ip_minus_nets
        ):

            errors.append(
                f"{acs.ref} IP+ and IP- are on the "
                "same net, so the sensor is bypassed."
            )

    return errors


# =========================================================
# RELAY VALIDATION
# =========================================================

def validate_relay(
    project: Project,
):
    errors = []

    relay = find_component(
        project,
        "RELAY",
    )

    if relay is None:

        return [
            "Relay K1 was not detected."
        ]

    names = {
        str(pin.name).upper()
        for pin in relay.pins
    }

    has_coil_plus = (
        "COIL+" in names
        or "COIL1" in names
        or "A1" in names
    )

    has_coil_minus = (
        "COIL-" in names
        or "COIL2" in names
        or "A2" in names
    )

    has_com = (
        "COM" in names
    )

    has_no = (
        "NO" in names
        or "CONTACT_NO" in names
    )

    if not has_coil_plus:

        errors.append(
            f"{relay.ref} has no obvious coil positive pin."
        )

    if not has_coil_minus:

        errors.append(
            f"{relay.ref} has no obvious coil negative pin."
        )

    if not has_com:

        errors.append(
            f"{relay.ref} has no COM contact."
        )

    if not has_no:

        errors.append(
            f"{relay.ref} has no NO contact."
        )

    # -----------------------------------------------------
    # Transistor driver
    # -----------------------------------------------------

    transistor = find_component(
        project,
        "TRANSISTOR",
        "NPN",
        "2N2222",
        "BC547",
        "MOSFET",
    )

    if transistor is None:

        errors.append(
            "Relay transistor/MOSFET driver was not detected."
        )

    # -----------------------------------------------------
    # Flyback diode
    # -----------------------------------------------------

    diode = find_component(
        project,
        "FLYBACK",
        "1N400",
        "DIODE",
    )

    if diode is None:

        errors.append(
            "Relay flyback diode was not detected."
        )

    return errors


# =========================================================
# PUMP VALIDATION
# =========================================================

def validate_pump(
    project: Project,
):
    errors = []

    pump_connector = get_component(
        project,
        "J2",
    )

    if pump_connector is None:

        errors.append(
            "J2 pump connector is missing."
        )

    else:

        if len(pump_connector.pins) < 2:

            errors.append(
                "J2 pump connector must have at least two pins."
            )

    relay = get_component(
        project,
        "K1",
    )

    if relay is None:

        relay = find_component(
            project,
            "RELAY",
        )

    if relay is None:

        errors.append(
            "Cannot validate pump switching because "
            "relay is missing."
        )

        return errors

    # -----------------------------------------------------
    # Find COM / NO
    # -----------------------------------------------------

    com_ref = f"{relay.ref}.COM"
    no_ref = f"{relay.ref}.NO"

    com_nets = get_nets_for_pin(
        project,
        com_ref,
    )

    no_nets = get_nets_for_pin(
        project,
        no_ref,
    )

    if not com_nets:

        errors.append(
            f"{com_ref} is not connected."
        )

    if not no_nets:

        errors.append(
            f"{no_ref} is not connected."
        )

    # -----------------------------------------------------
    # Pump connector
    # -----------------------------------------------------

    if pump_connector is not None:

        j2_refs = component_pin_refs(
            pump_connector
        )

        j2_nets = set()

        for ref in j2_refs:

            j2_nets.update(
                get_nets_for_pin(
                    project,
                    ref,
                )
            )

        if not j2_nets:

            errors.append(
                "J2 has no electrical connections."
            )

    return errors


# =========================================================
# POWER SHORT VALIDATION
# =========================================================

def validate_power_shorts(
    project: Project,
):
    errors = []

    forbidden = [
        ("+12V_RAW", "+5V"),
        ("+12V_RAW", "+3V3"),
        ("+12V_PROTECTED", "+5V"),
        ("+12V_PROTECTED", "+3V3"),
        ("+5V", "+3V3"),
    ]

    # A single connection object should represent
    # one net only. Detect suspicious net names.
    for connection in project.connections:

        name = connection.net.upper()

        for a, b in forbidden:

            if a in name and b in name:

                errors.append(
                    f"Suspicious combined power net: "
                    f"{connection.net}"
                )

    # Also check ESP explicitly.
    esp = find_component(
        project,
        "ESP8266",
        "ESP-12F",
        "ESP-12E",
    )

    if esp is not None:

        for pin in esp.pins:

            pin_ref = (
                f"{esp.ref}.{pin.name}"
            )

            nets = get_nets_for_pin(
                project,
                pin_ref,
            )

            for net in nets:

                if net.upper() in {
                    "+5V",
                    "5V",
                    "VCC_5V",
                }:

                    errors.append(
                        f"ESP8266 pin {pin_ref} is on 5V."
                    )

    return errors


# =========================================================
# BOM VALIDATION
# =========================================================

def validate_bom(
    project: Project,
):
    errors = []

    refs = {
        component.ref
        for component in project.components
    }

    if not project.bom:

        errors.append(
            "BOM is empty."
        )

        return errors

    for item in project.bom:

        if hasattr(item, "model_dump"):

            data = item.model_dump()

        elif isinstance(item, dict):

            data = item

        else:

            data = {}

        ref = data.get(
            "ref",
            "",
        )

        if ref not in refs:

            errors.append(
                f"BOM reference does not exist: {ref}"
            )

        quantity = data.get(
            "quantity",
            data.get(
                "qty",
                None,
            ),
        )

        if not isinstance(
            quantity,
            (int, float),
        ):

            errors.append(
                f"BOM quantity is invalid for {ref}."
            )

        elif quantity <= 0:

            errors.append(
                f"BOM quantity must be > 0 for {ref}."
            )

    return errors


# =========================================================
# MASTER ENGINEERING VALIDATION
# =========================================================

def validate_design(
    project: Project,
):

    checks = []

    # -----------------------------------------------------
    # Component references
    # -----------------------------------------------------

    refs = [
        component.ref
        for component in project.components
    ]

    duplicate_refs = sorted(
        {
            ref
            for ref in refs
            if refs.count(ref) > 1
        }
    )

    checks.append({
        "name": "Duplicate references",
        "status": (
            "ERROR"
            if duplicate_refs
            else "PASS"
        ),
        "detail": (
            "Duplicate references: "
            + ", ".join(duplicate_refs)
            if duplicate_refs
            else "All component references are unique."
        ),
    })

    # -----------------------------------------------------
    # Board
    # -----------------------------------------------------

    board_ok = (
        project.board.layers >= 1
        and project.board.width_mm > 20
        and project.board.height_mm > 20
    )

    checks.append({
        "name": "Board dimensions",
        "status": (
            "PASS"
            if board_ok
            else "ERROR"
        ),
        "detail": (
            f"{project.board.layers} layers, "
            f"{project.board.width_mm} x "
            f"{project.board.height_mm} mm"
        ),
    })

    # -----------------------------------------------------
    # Pin lookup
    # -----------------------------------------------------

    (
        pin_lookup,
        duplicate_pin_numbers,
        duplicate_pin_names,
    ) = build_pin_lookup(project)

    pin_errors = (
        duplicate_pin_numbers
        + duplicate_pin_names
    )

    checks.append({
        "name": "Component pins",
        "status": (
            "ERROR"
            if pin_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(pin_errors)
            if pin_errors
            else "Component pins are unique."
        ),
    })

    # -----------------------------------------------------
    # Connections
    # -----------------------------------------------------

    bad_nets = []

    for connection in project.connections:

        if len(connection.pins) < 2:

            bad_nets.append(
                connection.net
            )

    checks.append({
        "name": "Minimum net connections",
        "status": (
            "ERROR"
            if bad_nets
            else "PASS"
        ),
        "detail": (
            "Nets with fewer than two pins: "
            + ", ".join(bad_nets)
            if bad_nets
            else "All nets contain at least two pins."
        ),
    })

    # -----------------------------------------------------
    # Connection references
    # -----------------------------------------------------

    invalid_connections = []

    for connection in project.connections:

        for pin_ref in connection.pins:

            if pin_ref not in pin_lookup:

                invalid_connections.append(
                    pin_ref
                )

    checks.append({
        "name": "Connection references",
        "status": (
            "ERROR"
            if invalid_connections
            else "PASS"
        ),
        "detail": (
            "Invalid pins: "
            + ", ".join(
                sorted(
                    set(
                        invalid_connections
                    )
                )
            )
            if invalid_connections
            else "All connection pins exist."
        ),
    })

    # -----------------------------------------------------
    # Required components
    # -----------------------------------------------------

    required_refs = [
        "J1",
        "F1",
        "D1",
        "U1",
        "U2",
        "U3",
        "U4",
        "U5",
        "Q1",
        "K1",
        "D2",
        "J2",
    ]

    missing_required = [
        ref
        for ref in required_refs
        if ref not in refs
    ]

    checks.append({
        "name": "Required components",
        "status": (
            "ERROR"
            if missing_required
            else "PASS"
        ),
        "detail": (
            "Missing: "
            + ", ".join(missing_required)
            if missing_required
            else "Required component references exist."
        ),
    })

    # -----------------------------------------------------
    # Power architecture
    # -----------------------------------------------------

    power_errors = (
        validate_power_domains(
            project
        )
    )

    checks.append({
        "name": "Power architecture",
        "status": (
            "ERROR"
            if power_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(power_errors)
            if power_errors
            else "Input protection and regulator topology passed."
        ),
    })

    # -----------------------------------------------------
    # ESP
    # -----------------------------------------------------

    esp_errors = validate_esp(
        project
    )

    checks.append({
        "name": "ESP8266",
        "status": (
            "ERROR"
            if esp_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(esp_errors)
            if esp_errors
            else "ESP8266 power and required pins passed."
        ),
    })

    # -----------------------------------------------------
    # GPIO
    # -----------------------------------------------------

    gpio_errors = validate_gpio(
        project
    )

    checks.append({
        "name": "GPIO assignments",
        "status": (
            "ERROR"
            if gpio_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(gpio_errors)
            if gpio_errors
            else "GPIO4, GPIO5 and GPIO12 passed."
        ),
    })

    # -----------------------------------------------------
    # HC-SR04
    # -----------------------------------------------------

    hcsr04_errors = validate_hcsr04(
        project
    )

    checks.append({
        "name": "HC-SR04",
        "status": (
            "ERROR"
            if hcsr04_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(hcsr04_errors)
            if hcsr04_errors
            else "HC-SR04 power and level shifting passed."
        ),
    })

    # -----------------------------------------------------
    # ACS712
    # -----------------------------------------------------

    acs_errors = validate_acs712(
        project
    )

    checks.append({
        "name": "ACS712",
        "status": (
            "ERROR"
            if acs_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(acs_errors)
            if acs_errors
            else "ACS712 topology passed."
        ),
    })

    # -----------------------------------------------------
    # Relay
    # -----------------------------------------------------

    relay_errors = validate_relay(
        project
    )

    checks.append({
        "name": "Relay",
        "status": (
            "ERROR"
            if relay_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(relay_errors)
            if relay_errors
            else "Relay driver and flyback structure passed."
        ),
    })

    # -----------------------------------------------------
    # Pump
    # -----------------------------------------------------

    pump_errors = validate_pump(
        project
    )

    checks.append({
        "name": "Pump",
        "status": (
            "ERROR"
            if pump_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(pump_errors)
            if pump_errors
            else "Pump connector and relay switching passed."
        ),
    })

    # -----------------------------------------------------
    # Power shorts
    # -----------------------------------------------------

    short_errors = validate_power_shorts(
        project
    )

    checks.append({
        "name": "Power domain separation",
        "status": (
            "ERROR"
            if short_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(short_errors)
            if short_errors
            else "No obvious forbidden power-domain shorts."
        ),
    })

    # -----------------------------------------------------
    # BOM
    # -----------------------------------------------------

    bom_errors = validate_bom(
        project
    )

    checks.append({
        "name": "BOM consistency",
        "status": (
            "ERROR"
            if bom_errors
            else "PASS"
        ),
        "detail": (
            "; ".join(bom_errors)
            if bom_errors
            else "BOM is consistent with components."
        ),
    })

    # -----------------------------------------------------
    # Engineering review
    # -----------------------------------------------------

    checks.append({
        "name": "Engineering review",
        "status": "REVIEW",
        "detail": (
            "Software validation is not fabrication approval. "
            "Verify pump startup current, relay rating, fuse "
            "rating, regulator thermal dissipation, TVS "
            "selection, resistor divider limits, ACS712 "
            "variant, PCB creepage/clearance, footprints and "
            "manufacturer datasheets before fabrication."
        ),
    })

    return checks


# =========================================================
# GET VALIDATION ERRORS
# =========================================================

def get_validation_errors(
    checks,
):

    errors = []

    for check in checks:

        if (
            str(
                check.get(
                    "status",
                    "",
                )
            ).upper()
            == "ERROR"
        ):

            errors.append({
                "name": check.get(
                    "name",
                    "Unknown",
                ),
                "status": "ERROR",
                "detail": check.get(
                    "detail",
                    "",
                ),
            })

    return errors


# =========================================================
# REPAIR DESIGN
# =========================================================

def repair_design(
    project: Project,
    errors: list[dict[str, Any]],
    original_prompt: str,
) -> Project:

    project_json = project.model_dump_json(
        indent=2
    )

    errors_json = json.dumps(
        errors,
        indent=2,
    )

    repair_prompt = f"""
Repair the following CircuitAI Studio electrical design.

USER REQUEST:
{original_prompt}

CURRENT DESIGN:
{project_json}

VALIDATION ERRORS:
{errors_json}

Return a COMPLETE corrected Project.

Do not remove required user functionality.

Fix every ERROR.

Do not create fake connections.

Do not invent nonexistent pins.

Do not create duplicate references.

Verify all of the following:

- unique component references
- unique pin numbers
- unique pin names
- all connection references exist
- J1 exists
- F1 exists
- F1 is physically in series
- F1 input and output are different nets
- TVS exists
- TVS is after the fuse
- TVS connects +12V_PROTECTED to GND
- 5V regulator exists
- 5V regulator input is +12V_PROTECTED
- 5V regulator output is +5V
- 3.3V regulator exists
- 3.3V regulator input is +5V
- 3.3V regulator output is +3V3
- ESP8266 exists
- ESP8266 VCC -> +3V3
- ESP8266 GND -> GND
- ESP8266 never connects to +5V
- GPIO4 -> HC-SR04 TRIG
- GPIO5 -> HC-SR04 ECHO divider
- GPIO12 -> relay driver
- HC-SR04 VCC -> +5V
- HC-SR04 GND -> GND
- HC-SR04 ECHO is not directly connected to GPIO5
- ACS712 exists
- ACS712 has IP+, IP-, GND, FILTER, VIOUT and VCC
- ACS712 VCC -> +5V
- ACS712 GND -> GND
- ACS712 FILTER has a capacitor to GND
- ACS712 VIOUT is scaled before ADC
- ACS712 IP+ and IP- are in the pump current path
- IP+ and IP- are not on the same net
- relay coil is separate from relay contacts
- relay coil is transistor controlled
- flyback diode is across relay coil
- relay COM and NO switch pump power
- J2 pump connector exists
- pump current path is complete
- +12V and +5V are not shorted
- +12V and +3V3 are not shorted
- +5V and +3V3 are not shorted
- BOM matches components

Return ONLY JSON.
"""

    raw = ask_gemini(
        SYSTEM_PROMPT,
        repair_prompt,
    )

    repaired = parse_project(
        raw
    )

    return ensure_bom(
        repaired
    )


# =========================================================
# GENERATE DESIGN
# =========================================================

def generate_design(
    prompt: str,
) -> Project:
    """
    Generate a circuit design using Gemini.

    Process:

    1. Generate project.
    2. Parse project.
    3. Validate project.
    4. Automatically repair validation errors.
    5. Revalidate.
    6. Return only when no ERROR remains.
    """

    print("\n" + "=" * 70)
    print("CIRCUITAI DESIGN GENERATION START")
    print("=" * 70)

    print("User prompt:")
    print(prompt)

    print("=" * 70)

    user_prompt = f"""
Create a complete electrical design for this user request:

{prompt}

The design will be checked by an engineering validation
layer.

Generate:

- complete component list
- realistic component pins
- realistic footprints
- manufacturer part where appropriate
- power architecture
- input protection
- fuse
- TVS
- 5V regulation
- 3.3V regulation
- ESP8266 ESP-12F
- HC-SR04
- HC-SR04 ECHO voltage divider
- ACS712
- ACS712 ADC voltage divider
- relay
- transistor relay driver
- relay flyback diode
- pump connector
- complete pump current path
- BOM
- board information

Required reference preference:

J1 = power input
F1 = fuse
D1 = TVS
U1 = ESP8266
U2 = 5V regulator
U3 = 3.3V regulator
U4 = HC-SR04
U5 = ACS712
Q1 = relay driver transistor
K1 = relay
D2 = flyback diode
J2 = pump connector

Before returning the design, internally verify:

1. Unique references.
2. Unique pins.
3. Valid connection references.
4. No missing power paths.
5. ESP8266 is never powered from 5V.
6. GPIO4 is used only for HC-SR04 TRIG.
7. GPIO5 is used only for HC-SR04 ECHO.
8. GPIO12 is used only for relay driver.
9. Fuse is in series.
10. TVS is after the fuse.
11. TVS connects protected power to GND.
12. 5V regulator receives protected 12V.
13. 3.3V regulator receives 5V.
14. HC-SR04 ECHO is level shifted.
15. ACS712 carries pump current.
16. ACS712 VIOUT is scaled before ADC.
17. Relay coil is transistor driven.
18. Flyback diode is across relay coil.
19. Relay contacts switch pump power.
20. Pump current path is complete.
21. +12V, +5V and +3V3 are not shorted.
22. BOM matches components.

Return ONLY JSON.
"""

    # -----------------------------------------------------
    # FIRST GENERATION
    # -----------------------------------------------------

    print(
        "\n[1/4] Sending design request to Gemini..."
    )

    raw = ask_gemini(
        SYSTEM_PROMPT,
        user_prompt,
    )

    print(
        "[2/4] Gemini response received."
    )

    print(
        f"Response size: {len(raw):,} characters"
    )

    # -----------------------------------------------------
    # PARSE
    # -----------------------------------------------------

    print(
        "[3/4] Parsing Gemini JSON..."
    )

    project = parse_project(
        raw
    )

    print(
        "Project parsed successfully."
    )

    print(
        f"Name: {project.name}"
    )

    print(
        f"Components: {len(project.components)}"
    )

    print(
        f"Connections: {len(project.connections)}"
    )

    project = ensure_bom(
        project
    )

    print(
        f"BOM items: {len(project.bom)}"
    )

    # -----------------------------------------------------
    # VALIDATION
    # -----------------------------------------------------

    print(
        "\n[4/4] Running engineering validation..."
    )

    total_passes = (
        MAX_REPAIR_ATTEMPTS + 1
    )

    for attempt in range(
        total_passes
    ):

        print("\n" + "-" * 70)

        print(
            f"VALIDATION PASS "
            f"{attempt + 1}/{total_passes}"
        )

        print("-" * 70)

        checks = validate_design(
            project
        )

        errors = get_validation_errors(
            checks
        )

        print(
            f"Total checks: {len(checks)}"
        )

        print(
            f"Errors: {len(errors)}"
        )

        for check in checks:

            status = check.get(
                "status",
                "UNKNOWN",
            )

            print(
                f"[{status}] "
                f"{check.get('name')}"
            )

            if status == "ERROR":

                print(
                    f"       {check.get('detail')}"
                )

        # -------------------------------------------------
        # SUCCESS
        # -------------------------------------------------

        if not errors:

            print("\n" + "=" * 70)
            print("DESIGN GENERATION SUCCESS")
            print("=" * 70)

            print(
                f"Project: {project.name}"
            )

            print(
                f"Components: "
                f"{len(project.components)}"
            )

            print(
                f"Connections: "
                f"{len(project.connections)}"
            )

            print(
                f"BOM: "
                f"{len(project.bom)}"
            )

            return project

        # -------------------------------------------------
        # MAX REPAIR
        # -------------------------------------------------

        if attempt >= MAX_REPAIR_ATTEMPTS:

            error_summary = "; ".join(
                (
                    f"{error['name']}: "
                    f"{error['detail']}"
                )
                for error in errors
            )

            print("\n" + "=" * 70)
            print("DESIGN GENERATION FAILED")
            print("=" * 70)

            raise RuntimeError(
                "Gemini could not automatically repair "
                "the electrical design after "
                f"{MAX_REPAIR_ATTEMPTS} attempts. "
                f"Remaining errors: {error_summary}"
            )

        # -------------------------------------------------
        # REPAIR
        # -------------------------------------------------

        print(
            "\nStarting automatic repair "
            f"attempt {attempt + 1}..."
        )

        project = repair_design(
            project=project,
            errors=errors,
            original_prompt=prompt,
        )

        print(
            "Repair response parsed successfully."
        )

        project = ensure_bom(
            project
        )

        print(
            f"Repaired components: "
            f"{len(project.components)}"
        )

    raise RuntimeError(
        "Unexpected end of design generation."
    )


# =========================================================
# EXPORT
# =========================================================

def export_project(
    project: Project,
):

    bom_lines = [
        "Reference,Part,Value,Footprint,Qty"
    ]

    for item in project.bom:

        if hasattr(item, "model_dump"):

            data = item.model_dump()

        elif isinstance(item, dict):

            data = item

        else:

            data = {}

        ref = data.get(
            "ref",
            "",
        )

        part = data.get(
            "part",
            data.get(
                "name",
                "",
            ),
        )

        value = data.get(
            "value",
            "",
        )

        footprint = data.get(
            "footprint",
            "",
        )

        quantity = data.get(
            "quantity",
            data.get(
                "qty",
                1,
            ),
        )

        # CSV-safe escaping
        def csv_value(value):
            text = str(value)

            if (
                ","
                in text
                or '"'
                in text
                or "\n"
                in text
            ):

                text = (
                    '"'
                    + text.replace(
                        '"',
                        '""',
                    )
                    + '"'
                )

            return text

        bom_lines.append(
            ",".join(
                [
                    csv_value(ref),
                    csv_value(part),
                    csv_value(value),
                    csv_value(footprint),
                    csv_value(quantity),
                ]
            )
        )

    # -----------------------------------------------------
    # NETLIST
    # -----------------------------------------------------

    netlist_lines = []

    for connection in project.connections:

        netlist_lines.append(
            f"{connection.net}: "
            + ", ".join(
                connection.pins
            )
        )

    # -----------------------------------------------------
    # JSON
    # -----------------------------------------------------

    project_json = project.model_dump_json(
        indent=2
    )

    return {
        "project_name": project.name,

        "files": {

            "circuit.json":
                project_json,

            "BOM.csv":
                "\n".join(
                    bom_lines
                ),

            "netlist.txt":
                "\n".join(
                    netlist_lines
                ),

            "README_EXPORT.txt":
                (
                    "CircuitAI Studio project export.\n\n"
                    "The software validation layer passed "
                    "or the design was generated after "
                    "automatic repair.\n\n"
                    "This is not fabrication approval.\n\n"
                    "Verify voltage, current, pump startup "
                    "current, fuse rating, relay rating, TVS "
                    "selection, regulator thermal limits, "
                    "PCB clearances, footprints and "
                    "manufacturer requirements before "
                    "fabrication."
                ),
        },
    }
