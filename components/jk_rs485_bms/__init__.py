# Updated : 2026.12.20
# Version : 1.2.2
# GitHub  : https://github.com/Sleeper85/esphome-jk-rs485-bms

import esphome.codegen as cg
from esphome.components import jk_rs485_sniffer
import esphome.config_validation as cv
import esphome.final_validate as fv
from esphome.const import CONF_ID, CONF_PLATFORM
from ..jk_rs485_sniffer import CONF_JK_RS485_SNIFFER_ID, JK_RS485_SNIFFER_COMPONENT_SCHEMA, jk_rs485_sniffer_ns

CODEOWNERS = ["@syssi","@txubelaxu","@Sleeper85"]
AUTO_LOAD = ["jk_rs485_sniffer", "binary_sensor", "sensor", "switch", "text_sensor"]
MULTI_CONF = True

CONF_JK_RS485_BMS_ID = "jk_rs485_bms_id"
CONF_RS485_ADDRESS = "rs485_address"

jk_rs485_bms_ns = cg.esphome_ns.namespace("jk_rs485_bms")
JkRS485Bms = jk_rs485_bms_ns.class_("JkRS485Bms", cg.PollingComponent, jk_rs485_sniffer.JkRS485SnifferDevice)

CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(JkRS485Bms),
            cv.Required(CONF_RS485_ADDRESS): cv.int_range(min=0, max=15),
        }
    )
    .extend(cv.polling_component_schema("5s"))
    .extend(jk_rs485_sniffer.jk_rs485_sniffer_device_schema())
)

JK_RS485_BMS_COMPONENT_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_JK_RS485_BMS_ID): cv.use_id(JkRS485Bms),
    }
)

# The component reads these two entities itself : without them no cell info frame is decoded
# and the BMS never goes online. The keys are written out here, importing them from sensor.py
# and number/__init__.py would be a circular import
REQUIRED_ENTITIES = (
    ("sensor", "cell_count_real"),
    ("number", "cell_count_settings"),
)

# Checked on the whole configuration, not with cv.Required in the platform schemas : a
# cv.Required key is only checked when a block of that platform exists, so a config without
# any number block would still pass, and it would also be required in every other block of
# the same platform declared for that BMS
def _final_validate(config):
    full_config = fv.full_config.get()
    bms_id = config[CONF_ID]
    missing = [
        f"the '{key}' {domain}"
        for domain, key in REQUIRED_ENTITIES
        if not any(
            conf.get(CONF_PLATFORM) == "jk_rs485_bms"
            and conf.get(CONF_JK_RS485_BMS_ID) == bms_id
            and key in conf
            for conf in full_config.get(domain, [])
        )
    ]
    # Both are reported at once, so that the user does not have to validate twice
    if missing:
        raise cv.Invalid(
            f"jk_rs485_bms '{bms_id}' requires {' and '.join(missing)}, declared with "
            f"'platform: jk_rs485_bms' and 'jk_rs485_bms_id: {bms_id}'. "
            f"Without {'them' if len(missing) > 1 else 'it'} the cell info frames are not "
            "decoded and the BMS never goes online"
        )

FINAL_VALIDATE_SCHEMA = _final_validate

async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])                               # var definition: BMS (conf_id)
    await cg.register_component(var, config)                              # register var and its config
    await jk_rs485_sniffer.register_jk_rs485_bms_device(var, config)      # register the SNIFFER_DEVICE
    cg.add(var.set_address(config[CONF_RS485_ADDRESS]))                   #JK_RS485_BMS --> address
    hub = await cg.get_variable(config[CONF_JK_RS485_SNIFFER_ID])
    cg.add(var.set_sniffer_parent(hub))    