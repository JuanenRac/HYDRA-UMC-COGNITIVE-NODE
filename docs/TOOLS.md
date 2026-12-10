# Tools of the language model

Off by default. Set `HYDRA_UMC_COGNITIVE_NODE_TOOLS_CONFIG` to a JSON file with `"enabled": true` and the routes `GET /tools` and `POST /tools/check` exist; without it they answer 404.

A language model that can call a tool can be talked into calling it. The schema it is shown is advice; the check on the server is the rule. The node never carries out a call: it says whether a call is inside the list, and what an accepted call does is the decision of the caller (a person still confirms what moves hardware, see `docs/AUTONOMY.md`).

## The file

```json
{
  "enabled": true,
  "extra_low_level_parts": ["laser"],
  "tools": {
    "start_mission": {
      "description": "Start a catalogued mission.",
      "arguments": {
        "mission": {"type": "string", "enum": ["pcb-1", "pcb-2"]},
        "speed_percent": {"type": "integer", "min": 10, "max": 100},
        "dry_run": {"type": "boolean", "required": false}
      }
    }
  }
}
```

* A tool has a name (lower case letters, digits and underscores), a description and the arguments it declares. A tool that is not listed does not exist.
* An argument has a type (`string`, `integer`, `number`, `boolean`) and limits: an `enum`, or `min` and `max` for a number, or a `pattern` and a `max_length` for a text. A text without an enumeration or a shape cannot be declared, so a model cannot hand its own words to the machine. Arguments are required unless `required` is `false`.
* A tool has a `category`: `read` (it only looks) or `propose` (it asks for something; the caller must not carry it out without a person). Without one it is `propose`. The answers of `GET /tools` and `POST /tools/check` carry it.
* A name that stands for raw motion or raw access (`gcode`, `can_frame`, `register`, `firmware`, `flash`, `shell`, `exec`, `gpio`, `pwm`, `servo`, `jog`, `serial`, `write_`, ...) is refused when the file is read. `extra_low_level_parts` adds words to that list; none can be removed. This is only a second net: a list of words cannot catch every name (`move_arm`, `unlock_door`). The guarantee is in the loop of HYDRA-UMC-SERVER, which runs only its own readers and hands every other call back as a proposal.
* At most 64 tools, 16 arguments each, 64 values in an enumeration.

## Routes

* `GET /tools` answers the tools as a JSON schema (`parameters` with `properties`, `required`, `additionalProperties: false`) for the prompt of the model.
* `POST /tools/check` takes `{"call": {"tool": "start_mission", "arguments": {...}}}` and answers `{"accepted": true, "tool": ..., "arguments": {...}, "reason": ""}` with the arguments as understood (a whole number as an integer, a number as a float), or `{"accepted": false, "tool": ..., "reason": CODE}`.

Reason codes: `call_not_understood`, `call_unreadable`, `unknown_tool`, `arguments_not_object`, `arguments_too_large`, `unknown_argument:NAME`, `missing_argument:NAME`, `wrong_type:NAME`, `not_in_enum:NAME`, `out_of_range:NAME`, `too_long:NAME`, `pattern_mismatch:NAME`. A boolean is never a number, a number is always finite, and a call that breaks the check is a refusal, never an error.

Both routes need the bearer token (or the identity of the server) whenever one is set.
