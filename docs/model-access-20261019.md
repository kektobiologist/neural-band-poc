# Consumer-band model access — October 19, 2026

Read-only inventory of the user's band, firmware `7fada0507764+`, software
revision `1054928927`. Both connections completed enrolled-owner authentication.
All 40 setting descriptions were returned, followed by selected value reads.
No settings, model weights, firmware, or stream subscriptions were changed.

## Confirmed task selector

The band itself supplies this enum in setting 8, `data-collection-model`:

| Value | Band-provided name | Evidence |
| --- | --- | --- |
| 1 | `standby` | Advertised, not activated in this investigation |
| 2 | `active` | Advertised, not activated in this investigation |
| 3 | `handwriting` | Advertised, not activated in this investigation |
| 4 | `none` | Current value, read back successfully |
| 5 | `handwriting_cc` | Previously verified to deliver pipeline-3 handwriting |

Setting 7, `data-collection`, currently reads false. Therefore selector 4 does
not mean the band has no gesture model running: it is the data-collection
selector while data collection is off. The distinction between modes 3 and 5
is unresolved. The name suggests a combined handwriting/CC mode, but it does
not prove concurrent model scheduling or define what CC expands to.

These enum entries are explicit name/value pairs in description field 15,
repeated field 1; each entry has name field 1 and numeric value field 2. They
are not inferred from output pipeline numbers. The normal snapshot remains
collection=0 and selector=4. See [the verified handwriting sequence](protocol.md#handwriting-wire-sequence-and-decoding).

## Confirmed model-source controls

| Setting ID on this firmware | Name | Type | Current readback | Band description |
| --- | --- | --- | --- | --- |
| 29 | `load-flash-model` | Boolean | false | Load flash model on devicea |
| 31 | `load-model-bank-models` | Boolean | true | Load model bank models: disabled=fw default, enabled=bank |

Both reads returned success with a typed boolean value. The empty boolean
submessage for setting 29 represents false. Neither value was written.

This establishes an exposed model-source switch with documented firmware-default
versus bank semantics. It does not establish that an arbitrary file can be
installed, which models are in the bank, whether switching takes effect immediately,
or the relationship between this switch and `load-flash-model`.

## Current model identities

Device-info response is RPC response field 4. The saved Android 292 protobuf
schema names field 10 `allModelIds` and field 18 `experimentalModelIds`.
The live band returned:

| Field | Model IDs |
| --- | --- |
| 10, allModelIds | `cc_od_resetlstm_F1017719999_260108`; `ia_od_F1068590897_260418`; `hw_t59_f1076659698_260503`; `Ceres_BOD_v48`; `Ceres_PLI_Detect_v38`; `tightness_f1032497175_260207` |
| 18, experimentalModelIds | `cc_od_resetlstm_F1105975896_260701`; `ia_od_F1068590897_260418` |
| 5, modelNumber in the saved schema | `cc_od_resetlstm_F1105975896_260701` |
| 9, modelId | Absent |

Do not relabel field 5 as an active-model field or assume that field 18 is the
model-bank inventory. The differing CC identifiers and enabled bank are useful
correlations, not proof of which weights run. The names alone do not reveal
architecture, quantization, or training data.

## A concrete model-upload implementation in the companion app

Static inspection of the locally saved **Android 292** base APK found more than
an enum: the internal BLE CLI command `bulkTransfer` accepts `fileType=modelUpdate`
and a local `filePath`, then calls the wearable input service. This is evidence
from an older saved app, not a live execution of Android 294 or this firmware.

Trace in this APK:

1. `LX/FER.AMq` maps `modelUpdate` to type 2 and constructs `LX/FFh`.
2. `LX/FFh.call` invokes `IWearableInputService.Bff(String, byte)`.
3. `WearableInputService$2.Bff` reads the local file, calculates MD5, records its
   length, creates a transfer ID, and queues the transfer through `LX/FDa`.
4. `LX/FDh` names type 2 `BULK_DATA_TRANSFER_TYPE_MODEL_UPDATE`.

Recovered protobuf fields:

| Message | Fields |
| --- | --- |
| RpcRequest | 9 = bulkDataTransferReq |
| RpcResponse | 10 = bulkDataTransferResp |
| BulkDataTransferReq | 1 = infoRequest, 2 = chunkData, 3 = chunkNack |
| BulkDataTransferInfoRequest | 1 = transferHash, 2 = transferSize, 3 = transferType, 4 = transferID |
| ChunkData | 1 = transferID, 2 = chunkOffset, 3 = chunkData |
| BulkDataTransferResp | 1 = infoResponse, 2 = chunkAck, 3 = chunkNack |
| BulkDataTransferInfoResponse | 1 = transferState, 2 = memAvailable, 3 = initialChunkDataOffset, 4 = protocolVersion, 5 = transferID |
| ChunkAck | 1 = transferID, 2 = chunkOffset |
| ChunkNack | 1 = transferID, 2 = reason, 3 = isSender |

This establishes host-side file-upload machinery. No transfer request was sent.
MD5 here is a transfer checksum; it says nothing about authentication of the
model package. There is still no demonstrated custom-model acceptance, model
readback, or deciphered consumer model. The separate [earlier OTA investigation](firmware-format.md)
found an encrypted handwriting partition in a production package; its package
version differs from the currently connected band and its raw artifacts are
not present in this checkout. That result must not be presented as a fresh
inspection of the current model package.

## Additional inference and gesture controls on this firmware

`inf_filter` (1) advertises 13 array labels, in order:

`invalid`, `wake`, `active`, `text`, `none`, `tightness`, `emg_bod`,
`pli_detect`, `edd`, `cas_det`, `cas_cc`, `cas_tp`, `cas_grip`.

These are descriptor labels, not a list of working physical gestures or a
verified pipeline-ID map. The CAS/EDD names have not been decoded. The readback
contains 13 empty boolean entries; all are false by protobuf defaults. That
does not establish whether false means excluded or whether an all-false filter
has special behavior.

Other relevant settings:

| ID | Name | Observation |
| --- | --- | --- |
| 2 | `inf_downsample` | Description says max-based inference downsampling; current value 0 |
| 13 | `standby-gesture` | Boolean metadata |
| 14 | `wake-gesture` | Boolean metadata |
| 15 | `middle-wake-enabled` | Boolean metadata |
| 24/25 | `quat_stream_mode` / `quat_stream_frequency` | Orientation-stream configuration |
| 27 | `normalized-inference` | Current readback false |
| 28 | `use-custom-metadata` | Current readback false |
| 30 | `enable-partial-gestures` | Boolean metadata for including partial gestures |
| 36 | `index_ia_enabled` | Explicit enum: disabled=0, enabled=1; description names index instant-action gestures |
| 37 | `stream_in_standby` | Boolean metadata |

Metadata defaults are not used as current values; only the explicitly read
settings above have current-value claims. Setting IDs are firmware-specific.

## Evidence and remaining work

Ignored local evidence is under `captures/model-access-20261019/`:
`live-inventory.jsonl`, `model-source-readback.jsonl`, `live-metadata.json`,
`summary.json`, `dex-trace.txt`, `dex-bulk.txt`, and `dex-bulk-transport.txt`.
The capture files contain session material and must remain private. The summary
omits keys, device serial, and transport secrets. `summarize.py` verifies 40
distinct settings, all five selector pairs, successful read operations, and
the source-control/current collection values.

The two read-only probes and offline assertions passed. Android ADB reported
no connected phone, so the current companion cache and full Android 294 base APK
were not available for inspecting the current model-download/package handler.

Most useful next experiments:

1. Compare modes 3 and 5 with saved/restored settings, recording every pipeline
   and its shape, then coordinate a labeled handwriting/gesture trial.
2. Trace the current companion's model-package download and validation path;
   obtain an official package before considering any upload experiment.
3. Trace how model-bank metadata maps to `experimentalModelIds`; do not infer
   active weights from these lists alone.
