hl7_tea
==========
<img src="img/hl7_tea.png" alt="HL7 Tea" height="300"/>


**hl7_tea** is a package for parsing and transforming and manipulating and transmitting **HL7v2** data.

## Table of Contents
- [Installation](#installation)
- [Loading HL7v2 Data](#load-hl7v2-data)
- [Retrieving Data](#retriving-data)
- [Setting Field Values](#setting-field-values)
- [Inspecting Message](#inspecting-messages)
- [Data Mapping](#data-mapping)
- [Promotions](#promotions)
- [Tranformation](#transformation)
- [MLLP Data Transport](#mllp-data-transport)
- [Helper Functions](#helper_functions)
- [Development Requests](#development-requests)
- [Running the unittests](#running-the-unittests)


## Installation
You can install it using pip:
`pip install hl7_tea`


## Loading HL7v2 data
Example:
```python
from hl7_tea import Message
msg_str = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
EVN|A03|202403270202|||UNKNOWN^RUN^MIDNT^^^^^^^^^^U|20240326
PID|1||RC123^^^^MR^A~9872360649^^^^HCN^B~123^^^^PI^A~E456^^^^EMR^B~66292A7E8541^^^^PT^A||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1^ERERINZ1-1^IRM|LABTESTG1^Labtest^Generic Doc1^Doc1^^^MD^^^^^^XX|||||||||||RCR||CL|||||||||||||||||||RCH||DIS|||202309081450|202403260001|
GT1|768||Doe^Jane
ZFH|CVC|V|F||test1@gmail.com
ZFH|CVC|C|F||test2@gmail.com|hi^there"""

msg = Message(msg_str)
```

The field separator is read from the character immediately after `MSH`, and
the component, repetition, escape, and subcomponent separators are read from
MSH-2. They are preserved when adding segments or retrieving `msg.content`.
Messages without an MSH segment use the usual `|^~\&` defaults. An MSH-2 value
must contain at least four encoding characters. The separators are available
on `msg.encoding_chars` as `field_separator`, `component_separator`,
`field_repeat_seperator`, `escape_character`, and `sub_component_separator`.
MSH-1 and MSH-2 cannot be modified through field operations after parsing.

The `get_subfield` helper accepts an optional third argument for the component
separator; pass `msg.encoding_chars.component_separator` for messages with
custom encoding.
Paths can address subcomponents, for example `PID-3.1.2`. Mapping requires
source and destination messages to use the same encoding; an empty destination
inherits the source encoding.

To check the message structure, call `msg.validate()` for a list of errors, or
use `Message(msg_str, must_validate=True)` to raise `ValueError` if errors are found.
This checks the MSH segment, encoding characters and segment names; it does not
validate message types, HL7 versions, required fields, or profiles.

Field getters and setters work with raw HL7 values. To escape or unescape a
single primitive value explicitly, use `msg.escape_value(value)` and
`msg.unescape_value(value)`. These helpers support the delimiter escapes F, S,
R, E and T using the message's encoding characters. Other escape sequences
are not decoded and cause `unescape_value` to raise `ValueError`.
 

## Retrieving Data:
You can retrieve data by calling `get_field_one` or `get_field_all`.
`get_field_one` returns a string value and is the most commonly used method.
`get_field_all` returns a list of string. It can be used either when you have repeated fields or repeated segments.

Example 2:
```python
print(msg.get_field_all('PID-3'))
```

```shell
['RC123^^^^MR^A', '9872360649^^^^HCN^B', '123^^^^PI^A', 'E456^^^^EMR^B', '66292A7E8541^^^^PT^A']
```
The example below shows how you can loop through values using `get_field_all` and check a subfield using `get_subfield`.

Example:
```python
from hl7_tea.core import get_subfield
for pid3 in msg.get_field_all('PID-3'):
    if get_subfield(pid3, 6) == 'A':
        print('PID-3.5 = ', get_subfield(pid3, 5))
```

```shell
PID-3.5 =  MR
PID-3.5 =  PI
PID-3.5 =  PT
```

Example: You loop through the segments and inspect them or modify them in a loop:
```python
msg = Message(msg_str)
for seg in msg.segments:
    if seg.name == 'ZFH':
        print(seg.get_field_one('ZFH-5'))
```
```shell
test1@gmail.com
test2@gmail.com
```

Note that the segments variable is a list of Segment objects.

## Setting Field Values
To set field values use `set_field` as shown below:
```python
msg.set_field('ZFH-2', '123')
```

Example: This example shows how to set sub-fields:
```python
msg = Message(msg_str)
msg.set_field('PV1-6.3', 'XYZ')
print(msg.get_field_one('PV1-6'))
```

```shell
ER-ERIN1^ERERINZ1-1^XYZ
```

If you want to remove a field, use the `remove_field` method but be warned that this will shift all following fields.
```python
msg.remove_field('ZFH-2')
```
If you just want to empty the value, you must do it like this:
```python
msg.set_field('ZFH-2', '')
```
To remove one repetition instead of the entire field, pass
`field_repetition_index=1` (repetition indexes are one-based). The same option
can target a component or subcomponent in a single repetition.

## Inspecting Messages
The `content` property gives you the hl7 message.
```
res =  msg.content
```
Note that it uses carriage return rather than line feedback which can be confusing in the terminal.
If you cast msg to str, then it will have '\r\n' which is more suitable for terminal debugging.

## Data Mapping
There are currently 2 methods of mapping supported:
- **Direct Mapping:** you can specify the segment name and optionally the field and they will be directly copied
- **Conditional Mapping:** you can specify a condition in the form of a function and pass it to map.
The condition can be on the segment of the field. 
 
You can map fields using the method `direct_map`.
You can specify either the segment name, or field or subfield.

Example:
```python
from hl7_tea import Message
from hl7_tea.core.mapper import direct_map, conditional_map
src = Message(msg_str)
dst = Message()
direct_map(src, dst, ['MSH', 'PID', 'PV1-1', 'PV1-2', 'PV1-3', 'PV1-6.1'])
print(dst)
```

```shell
MSH|^~\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
PID|1||RC123^^^^MR^A~9872360649^^^^HCN^B~123^^^^PI^A~E456^^^^EMR^B~66292A7E8541^^^^PT^A||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1
```
Note that the mapper keeps the order of the segments.

Example: This example demonstrates **conditional mapping** of repeated fields.
```python
from hl7_tea import Message
from hl7_tea.core import get_subfield
from hl7_tea.core.mapper import direct_map, conditional_map

src = Message(msg_str)
dst = Message()
direct_map(src, dst,['MSH'])


dst.set_field('PID-3', '')
def pid3_mapping_condition(pid3)->bool:
    return get_subfield(pid3, 6) == 'A'

conditional_map(src, dst, 'PID-3', pid3_mapping_condition)
print(dst)
```

```shell
MSH|^~\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
PID|||RC123^^^^MR^A~123^^^^PI^A~66292A7E8541^^^^PT^A
```

## Promotions
Example 6: The example below demonstrate how you can promote properties:
```python
msg.promote({'message_type': 'MSH-9.1',
             'trigger_event': 'MSH-9.2'})
print(msg.get_promotion('message_type'))
```

```shell
ADT
```

## Transformation
Transformation allows you to substitute values in the message. Below is the list of possible substitutions:

| Value    | Description |
| --------- | ------- |
| {now}     | Inserts the current date/time in the 12 digit format        |
| {now.12}     | Same as {now}        |
| {now.14}     | Inserts the current date/time in the 14 digit format        |
| {random_num}          | Generates a random 6 digit number        |
| {random_first_name}          | Generates a random first name        |
| {random_last_name}          | Generates a random last name        |

Example: Put a random first name into PID-5.2 and print the value
```python
msg = Message(msg_str)
specs = {"PID-5.2": "{random_first_name}"}
msg.transform(specs)
fname = msg.get_field_one('PID-5.2')
print(fname)
```

## Helper Functions

Example: To get patient's age:
```python
print(msg.get_patient_age())
```

## MLLP Data Transport
You can use `send_message` to send mllp message. The method signature is shown below.
```python
send_message(msg, host, port, should_ack=False, timeout=5,
             ssl_context=None, max_message_size=10 * 1024 * 1024)
```
When `should_ack=True`, a complete framed acknowledgement is returned. An
invalid, rejected, or mismatched ACK raises `AcknowledgementError` from
`hl7_tea.mllp.sender`; incomplete frames and socket timeouts also raise.
The size limit applies to the received ACK.
Here is an example for sending and receiving MLLP messages:

Example: Sending a message:
```python
from hl7_tea.mllp.sender import send_message

msg_str = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
EVN|A03|202403270202|||UNKNOWN^RUN^MIDNT^^^^^^^^^^U|20240326
PID|1||RC123^^^^MR^A~9872360649^^^^HCN^B~123^^^^PI^A~E456^^^^EMR^B~66292A7E8541^^^^PT^A||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1^ERERINZ1-1^IRM|LABTESTG1^Labtest^Generic Doc1^Doc1^^^MD^^^^^^XX|||||||||||RCR||CL|||||||||||||||||||RCH||DIS|||202309081450|202403260001|
GT1|768||Doe^Jane
ZFH|CVC|V|F||test1@gmail.com
ZFH|CVC|C|F||test2@gmail.com|hi^there"""

send_message(msg_str, 'localhost', 6000)
```

Example: Receiving a message:
```python
from hl7_tea.mllp.listener import MllpListener
class Listener(MllpListener):
    def handle_data(self, msg):
        print('PID-7=', msg.get_field_one('PID-7'))

listener = Listener()
listener.start(6000)
```

The listener reads complete MLLP frames, supports multiple frames per
connection, and acknowledges after `handle_data` succeeds. Handler failures
produce an `AE` acknowledgement when acknowledgements are enabled. Incoming
messages are structurally validated, and MSH-10 is required when sending an ACK.
`MllpListener(timeout=30, max_message_size=10 * 1024 * 1024)` configures the
socket timeout in seconds and maximum incoming frame payload in bytes.

To build a framed ACK yourself, use `MLLPAcknowledgement`. The ACK code
defaults to `AA`. You can also pass `AE`, `AR`, `CA`, `CE`, or `CR`; any other
code raises `ValueError`. The message must have a non-empty MSH-10, which is
copied into MSH-10 and MSA-2. The ACK swaps the original sending and receiving
applications and facilities:

```python
from hl7_tea.mllp.acknowledgement import MLLPAcknowledgement

ack_frame = MLLPAcknowledgement(msg_str, 'AE').ack_message
```

TLS is optional and must be configured on both peers. Supply configured
`ssl.SSLContext` objects; for example:

```python
import ssl
from hl7_tea.mllp.listener import MllpListener
from hl7_tea.mllp.sender import send_message

server_tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
server_tls.load_cert_chain("server-cert.pem", "server-key.pem")
listener = MllpListener(ssl_context=server_tls)

client_tls = ssl.create_default_context(cafile="trusted-ca.pem")
send_message(msg_str, "hl7.example.org", 6000, should_ack=True,
             ssl_context=client_tls)
```

Configure certificates, hostname verification, and any mutual-TLS requirements
according to the deployment. The listener logs message IDs at debug level and
logs exception details when handling fails.

## Development Requests
Feel free to reach out if you want to request a new feature.

## Running the unittests
Developers can run the tests this way:

`python -m unittest discover -v`
