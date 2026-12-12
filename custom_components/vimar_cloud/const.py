"""Constants for the Vimar Cloud integration."""

DOMAIN = "vimar_cloud"

# Cloud endpoints
VIMAR_CLOUD_HOST = "prod.vimar.cloud"
VIMAR_AUTH_URL = f"https://{VIMAR_CLOUD_HOST}/auth/realms/vimaruser/protocol/openid-connect/token"
VIMAR_OAUTH_AUTH_URL = f"https://{VIMAR_CLOUD_HOST}/auth/realms/vimaruser/protocol/openid-connect/auth"
VIMAR_WS_URL = f"wss://{VIMAR_CLOUD_HOST}/wssmqtt/deviceproxy"
VIMAR_API_URL = f"https://{VIMAR_CLOUD_HOST}/api/v1"
VIMAR_NGV_URL = f"https://{VIMAR_CLOUD_HOST}/ngvcloud"

# OAuth2
VIMAR_CLIENT_ID = "mobile-user-view2"
VIMAR_REDIRECT_URI = "com.prova.app:/oauth2redirect/example-provide"

# Config entry keys
CONF_DUID = "duid"
CONF_PLANT_UID = "plant_uid"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_PLANT_NAME = "plant_name"

# Token
TOKEN_REFRESH_MARGIN = 60
KEEPALIVE_INTERVAL = 25
# Do not integrate energy across long gaps in cloud updates.
MAX_ENERGY_SAMPLE_GAP = 300
# Network timeouts for authentication/token operations.
HTTP_TIMEOUT_SECONDS = 30

# SFE types — shutters
SFE_STATE_SHUTTER = "SFE_State_Shutter"
SFE_CMD_SHUTTER = "SFE_Cmd_Shutter"

# Shutter command values
SHUTTER_CMD_OPEN = "0"
SHUTTER_CMD_CLOSE = "100"
SHUTTER_CMD_STOP = "Stop"

# SFE types — scenes
SFE_CMD_EXECUTE = "SFE_Cmd_Execute"
SFE_CMD_DOWN_KEY = "SFE_Cmd_DownKey_ActiveScene"
SFE_STATE_EXECUTED = "SFE_State_Executed"
SFE_STATE_LOCKED = "SFE_State_Locked"
SFE_STATE_SF_LIST = "SFE_State_SFList"

# SFE types — lights
SFE_STATE_ONOFF = "SFE_State_OnOff"
SFE_STATE_BRIGHTNESS = "SFE_State_Brightness"
SFE_CMD_ONOFF = "SFE_Cmd_OnOff"
SFE_CMD_BRIGHTNESS = "SFE_Cmd_Brightness"

# SFE types — energy
SFE_STATE_GLOBAL_ACTIVE_POWER = "SFE_State_GlobalActivePowerConsumption"
# Impianti con fotovoltaico (02963 su scambio e produzione).
# Scambio: positivo = prelievo dalla rete, negativo = immissione in rete.
SFE_STATE_GLOBAL_ACTIVE_EXCHANGE = "SFE_State_GlobalActivePowerExchange"
SFE_STATE_GLOBAL_ACTIVE_PRODUCTION = "SFE_State_GlobalActivePowerProduct"
SFE_STATE_LOADS_PRIORITY = "SFE_State_LoadsPriority"
SFE_STATE_GLOBAL_THRESHOLD = "SFE_State_GlobalThreshold"
SFE_CMD_GLOBAL_THRESHOLD = "SFE_Cmd_GlobalThreshold"
SFE_CMD_LOADS_PRIORITY = "SFE_Cmd_LoadsPriority"
SFE_CMD_TIMED_DYNAMIC_MODE = "SFE_Cmd_TimedDynamicMode"

# SFE types — load control
SFE_STATE_LOAD_ID = "SFE_State_LoadId"
SFE_STATE_LOAD = "SFE_State_Load"
SFE_STATE_FORCED_ON_TIME = "SFE_State_ForcedOnTime"
SFE_CMD_LOAD = "SFE_Cmd_Load"

# Load states
LOAD_STATE_AUTO = "Auto"
LOAD_STATE_AUTO_ON = "Auto on"
LOAD_STATE_AUTO_OFF = "Auto off"
LOAD_STATE_FORCED_ON = "Forced on"
LOAD_STATE_FORCED_OFF = "Forced off"

# Message functions
FUNC_ATTACH = "attach"
FUNC_DETACH = "detach"
FUNC_REGISTER = "register"
FUNC_GETSTATUS = "getstatus"
FUNC_DOACTION = "doaction"
FUNC_CHANGESTATUS = "changestatus"
FUNC_SFDISCOVERY = "sfdiscovery"
FUNC_KEEPALIVE = "keepalive"
FUNC_GETLOG = "getlog"

# SF categories
SF_CATEGORY_PLANT = "Plant"
SF_CATEGORY_BIGDATA = "BigData"

# SFE types — climate / thermostat
SFE_STATE_AMBIENT_TEMPERATURE = "SFE_State_AmbientTemperature"
SFE_STATE_AMBIENT_SETPOINT = "SFE_State_AmbientSetpoint"
SFE_STATE_HVAC_MODE = "SFE_State_HVACMode"
SFE_STATE_CHANGE_OVER_MODE = "SFE_State_ChangeOverMode"
SFE_STATE_OUT_STATUS = "SFE_State_OutStatus"
SFE_CMD_HVAC_MODE = "SFE_Cmd_HVACMode"
SFE_CMD_AMBIENT_SETPOINT = "SFE_Cmd_AmbientSetpoint"
SFE_CMD_CHANGE_OVER_MODE = "SFE_Cmd_ChangeOverMode"

# Thermostat advanced setpoints — states
SFE_STATE_HEAT_REDUCTION_SETPOINT = "SFE_State_HeatReductionSetpoint"
SFE_STATE_HEAT_PROTECTION_SETPOINT = "SFE_State_HeatProtectionSetpoint"
SFE_STATE_HEAT_ABSENCE_SETPOINT = "SFE_State_HeatAbsenceSetpoint"
SFE_STATE_COOL_REDUCTION_SETPOINT = "SFE_State_CoolReductionSetpoint"
SFE_STATE_COOL_ABSENCE_SETPOINT = "SFE_State_CoolAbsenceSetpoint"

# Thermostat advanced setpoints — commands
SFE_CMD_HEAT_REDUCTION_SETPOINT = "SFE_Cmd_HeatReductionSetpoint"
SFE_CMD_HEAT_PROTECTION_SETPOINT = "SFE_Cmd_HeatProtectionSetpoint"
SFE_STATE_COOL_PROTECTION_SETPOINT = "SFE_State_CoolProtectionSetpoint"
SFE_CMD_COOL_PROTECTION_SETPOINT = "SFE_Cmd_CoolProtectionSetpoint"
# Start/stop optimization ("Anticipazione" in the View app): "True" / "False"
SFE_STATE_START_STOP_OPTIMIZATION = "SFE_State_StartStopOptimization"
SFE_CMD_START_STOP_OPTIMIZATION = "SFE_Cmd_StartStopOptimization"
SFE_CMD_HEAT_ABSENCE_SETPOINT = "SFE_Cmd_HeatAbsenceSetpoint"
SFE_CMD_COOL_REDUCTION_SETPOINT = "SFE_Cmd_CoolReductionSetpoint"
SFE_CMD_COOL_ABSENCE_SETPOINT = "SFE_Cmd_CoolAbsenceSetpoint"

# Thermostat weekly programs — T1/T2/T3 temperatures (JSON list of 3 floats) and the week
# (JSON list of 7 days, Monday first, each a list of slots with the level 1, 2 or 3; 72 slots of
# 20 minutes on the thermostats seen so far). Cooling has its own copy of both.
SFE_STATE_HEAT_PROGRAM_SETPOINTS = "SFE_State_HeatProgramSetpoints"
SFE_STATE_COOL_PROGRAM_SETPOINTS = "SFE_State_CoolProgramSetpoints"
SFE_STATE_HEAT_PROGRAM_WEEKLY = "SFE_State_HeatProgramWeekly"
SFE_STATE_COOL_PROGRAM_WEEKLY = "SFE_State_CoolProgramWeekly"
SFE_CMD_HEAT_PROGRAM_SETPOINTS = "SFE_Cmd_HeatProgramSetpoints"
SFE_CMD_COOL_PROGRAM_SETPOINTS = "SFE_Cmd_CoolProgramSetpoints"
SFE_CMD_HEAT_PROGRAM_WEEKLY = "SFE_Cmd_HeatProgramWeekly"
SFE_CMD_COOL_PROGRAM_WEEKLY = "SFE_Cmd_CoolProgramWeekly"

# Mode the thermostat takes when it is switched on / off from outside the app (keypad,
# HomeKit...). The gateway accepts Auto / Manual / Reduction for on and Off / Protection / Absence for off.
SFE_STATE_ON_BEHAVIOUR = "SFE_State_OnBehaviour"
SFE_STATE_OFF_BEHAVIOUR = "SFE_State_OffBehaviour"
SFE_CMD_ON_BEHAVIOUR = "SFE_Cmd_OnBehaviour"
SFE_CMD_OFF_BEHAVIOUR = "SFE_Cmd_OffBehaviour"

# Duration of the timed manual mode, in minutes
SFE_STATE_TIMED_MANUAL = "SFE_State_TimedManual"
SFE_CMD_TIMED_MANUAL = "SFE_Cmd_TimedManual"

# HVAC mode values (Vimar)
HVAC_MODE_VIMAR_OFF = "Off"
HVAC_MODE_VIMAR_AUTO = "Auto"
HVAC_MODE_VIMAR_TIMED_MANUAL = "Timed manual"
HVAC_MODE_VIMAR_MANUAL = "Manual"  # manuale permanente
HVAC_MODE_VIMAR_REDUCTION = "Reduction"    # riduzione (setpoint *ReductionSetpoint)
HVAC_MODE_VIMAR_ABSENCE = "Absence"        # assenza (setpoint *AbsenceSetpoint)
HVAC_MODE_VIMAR_PROTECTION = "Protection"  # protezione antigelo (HeatProtectionSetpoint)

# Change-over mode values (Vimar)
CHANGE_OVER_HEATING = "Heating"
CHANGE_OVER_COOLING = "Cooling"

# Out-status values (Vimar)
OUT_STATUS_OFF = "Off"
OUT_STATUS_HEAT = "Heat"
OUT_STATUS_COOL = "Cool"

# sstype → model label (shown in HA device info)
SSTYPE_LABELS = {
    "SS_Light_Switch": "Switch",
    "SS_Light_Dimmer": "Dimmer",
    "SS_Energy_Load": "Actuator",
    "SS_Energy_Measure1P": "Actuator",
    "SS_Energy_LoadControl1P": "Energy Meter",
    "SS_Shutter_Position": "Cover",
    "SS_Scene_Executor": "Scene",
    "SS_Clima_Zone": "Thermostat",
    "SS_Automation_OnOff": "Automation Switch",
}

# Gateway model label
GATEWAY_MODEL = "Gateway IoT"
ENERGY_MANAGER_MODEL = "Energy Meter"
