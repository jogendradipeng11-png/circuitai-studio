from .models import Project, Board, Component, Pin, Connection

def generate_design(prompt: str) -> Project:
    text = prompt.lower()

    components = [
        Component("U1","ESP8266 WiFi Module","ESP-12F","RF_Module:ESP-12E",
                  [Pin("1","GND","power_in"),Pin("3","EN","input"),Pin("8","VCC","power_in")],"ESP-12F"),
        Component("J1","Power Input","12V","TerminalBlock:2Pin",
                  [Pin("1","+12V"),Pin("2","GND")]),
        Component("F1","Fuse","2A","Fuse:Fuse_1206",
                  [Pin("1","IN"),Pin("2","OUT")]),
        Component("D1","TVS Diode","SMBJ18A","Diode_SMD:D_SMA",
                  [Pin("1","A"),Pin("2","K")]),
        Component("U2","Buck Regulator","12V-to-5V","Converter_DCDC:Module",
                  [Pin("1","VIN"),Pin("2","GND"),Pin("3","VOUT")]),
        Component("K1","Relay","12V SPDT","Relay_THT:Relay_SPDT",
                  [Pin("1","COIL+"),Pin("2","COIL-"),Pin("3","COM"),Pin("4","NO")]),
        Component("Q1","N-MOSFET","Logic Level","Package_TO_SOT_THT:TO-220-3",
                  [Pin("1","G"),Pin("2","D"),Pin("3","S")]),
        Component("D2","Flyback Diode","1N4007","Diode_THT:D_DO-41",
                  [Pin("1","A"),Pin("2","K")]),
        Component("BZ1","Buzzer","5V Active","Buzzer_Beeper:Buzzer_12x9.5RM7.6",
                  [Pin("1","+"),Pin("2","-")]),
        Component("J2","Ultrasonic Sensor","HC-SR04","Connector_PinHeader_2.54mm:PinHeader_1x04",
                  [Pin("1","VCC"),Pin("2","TRIG"),Pin("3","ECHO"),Pin("4","GND")]),
        Component("J3","Pump Output","LOAD","TerminalBlock:2Pin",
                  [Pin("1","NO"),Pin("2","GND")])
    ]

    if "acs712" in text or "current sensor" in text or "current" in text:
        components.append(Component("U3","Current Sensor","ACS712","Module:ACS712",
          [Pin("1","VCC"),Pin("2","OUT"),Pin("3","GND"),Pin("4","IP+"),Pin("5","IP-")],"ACS712"))

    connections = [
        Connection("+12V_RAW",["J1.1","F1.1","D1.2","U2.1","K1.1"]),
        Connection("GND",["J1.2","D1.1","U2.2","U1.1","J2.4","BZ1.2","Q1.3"]),
        Connection("+5V",["U2.3","U1.8","J2.1","BZ1.1"]),
        Connection("PUMP_RELAY_COIL",["K1.2","Q1.2"]),
        Connection("RELAY_DRIVE",["U1.3","Q1.1"]),
        Connection("ULTRASONIC_TRIG",["U1.3","J2.2"]),
        Connection("ULTRASONIC_ECHO",["J2.3"]),
        Connection("PUMP_NO",["K1.4","J3.1"]),
        Connection("PUMP_GND",["J3.2","J1.2"])
    ]
    if len(components) > 11:
        connections += [
            Connection("+5V_SENSOR",["U3.1"]),
            Connection("GND_SENSOR",["U3.3"]),
            Connection("CURRENT_SENSE",["U3.2"])
        ]

    bom = [{"ref":c.ref,"part":c.name,"value":c.value,"footprint":c.footprint,"qty":1} for c in components]
    return Project(
        name="AI Generated Circuit",
        description=prompt,
        board=Board(),
        components=components,
        connections=connections,
        bom=bom
    )

def validate_design(project: Project):
    checks = []
    refs = [c.ref for c in project.components]
    checks.append({"name":"Duplicate references","status":"PASS" if len(refs)==len(set(refs)) else "ERROR"})
    checks.append({"name":"Board dimensions","status":"PASS" if project.board.width_mm>20 and project.board.height_mm>20 else "WARNING"})
    checks.append({"name":"Power input","status":"PASS" if "J1" in refs else "ERROR"})
    for net in project.connections:
        checks.append({"name":f"Net {net.net}","status":"PASS" if len(net.pins)>=2 else "WARNING",
                       "detail":"Connected" if len(net.pins)>=2 else "Only one pin is connected"})
    checks.append({"name":"Engineering review","status":"REVIEW",
                   "detail":"Verify voltage, current, isolation, creepage/clearance, protection, thermal limits and manufacturer rules before fabrication."})
    return checks

def export_project(project: Project):
    return {
        "project_name": project.name,
        "files": {
            "circuit.json": project.model_dump_json(indent=2),
            "BOM.csv": "Reference,Part,Value,Footprint,Qty\n" + "\n".join(
                f"{x['ref']},{x['part']},{x['value']},{x['footprint']},{x['qty']}" for x in project.bom),
            "netlist.txt": "\n".join(f"{n.net}: {', '.join(n.pins)}" for n in project.connections),
            "README_EXPORT.txt": "CircuitAI Studio project export. Convert through the KiCad adapter after engineering review."
        }
    }
