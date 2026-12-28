# Glasses handwriting lifecycle and automatic spaces

Investigated October 19, 2026. The user clarified that automatic spaces appear
in the **glasses' handwriting tutorial**, and in WhatsApp/Messenger text entry
on the glasses. There is no phone-app tutorial in this observation.

A glasses-side diagnostic bundle was successfully retrieved later in this
investigation (see the collection section below). It confirms a direct band
connection and exposes handwriting configuration and state history. Earlier
static evidence identified a richer handwriting decoder in the saved Meta
AI 294.1.0.25.165 native libraries. It includes word dictionaries, neural
language-model resources, configurable space handling, and editable text
results. This is evidence about code shipped in the companion APK, not a
capture proving which implementation or configuration runs on the glasses.
The exact glasses-to-band activation and shutdown packets remain uncaptured.

## Evidence by stage

| Stage | Evidence recovered | Still unverified on the glasses |
| --- | --- | --- |
| Enter handwriting | Native `Handwriting::decode` has a call-site log stating that it sets the wristband to `HANDWRITING_CC`. Android 292's configuration writer serializes mode through `ConfigReq.mode`, field 9. | Actual RPC sequence, stream selection, priority/focus, and settings used by the tutorial or messaging apps |
| Receive inference | Android wraps `RawInferenceSample` in `EmgInferenceEvent` and converts the channels byte buffer into float values. The native decoder has callbacks for both `EmgInferenceEvent` and `EmgInferenceTextEvent`. | Which stream the glasses subscribe to, whether scores or representations differ from our collection mode |
| Decode | Current native code contains `constructHandwritingEngineFactory`, `setupCtrlLive`, `TunaResultEmitter`, and `createLiveTunaCallback`. | Factory type, actual loaded bundle, parameters, and active branches on the glasses |
| Update text | Handwriting event types include insert, correction, replacement, suggestion, set-buffer, cursor movement, reset, session start, and commit-message. | Which events the glasses UI consumes and when it displays or revises a word |
| Exit handwriting | Native APIs have cancellation, decoder reset, and context teardown paths. Our own implementation restores both setting values and disables streams. | The glasses' unsubscribe/restore sequence; whether they restore a mode, release focus, or use another mechanism |

Do not substitute our Uniband data-collection sequence for an observed official
sequence. It is a working alternative access path. Config mode enums and the
Uniband model selector are separate schemas; their values must not be generalized
from one another without checking.

## Stream fields and packet interpretation

Android 292's generated `StreamControlReq` constants resolve two previously
unnamed fields used by our implementation:

| Field | Schema name |
| --- | --- |
| 4 | `enableRawInference` |
| 22 | `enableUniband` |
| 23 | `enablePipelineEvent` |
| 42 | `enableRawInferenceDetector` |
| 43 | `enableInferenceText` |

The corresponding response uses `enabled...` names. Stream priorities and
focus also exist (`priority` 35, `streams` 36, `useCaseFocusName` 37 in the
request). These names establish schema intent, not support or necessity of
each field on our current firmware.

**InferenceText is not proof of completed text from the band.** The protobuf
descriptor embedded in the current native library defines
`com.meta.wearable.EmgInferenceTextEvent` as:

| Field | Type/name |
| --- | --- |
| 1 | bytes `device_uuid` |
| 2 | `com.oculus.wearableinputservice.RawInferenceSample` `sample` |
| 3 | uint64 `receipt_timestamp_us` |
| 4 | bytes `uuid` |

The ordinary `EmgInferenceEvent` also wraps `RawInferenceSample`. The meaning
of the separate subscription/dispatch routes needs a runtime trace; neither
wrapper includes a finished UTF-8 sentence.

`RawInferenceSample` fields: sequence=1, device timestamp=2, channels bytes=3,
EMG batch low/high=4/5, IMU sequence=6, device latency=7, inference-trigger EMG
offset=8, IMU index=9, pipeline type=10. Our observed pipeline-3 samples have
100 little-endian float32 log-probabilities and arrive around 6.4 Hz.

Pipeline events have distinct arms for rLSTM swap, heartbeat, start, and
parameter change. Start/change can carry pipeline metadata, user metadata,
and sequence-number alignment. These are worth retaining alongside scores;
the field's name alone does not establish that we received all such events.

## Evidence for richer text decoding

The current split APK's `liboacrair_accounts.so` contains:

- `constructHandwritingEngineFactory` at ELF VA `0x1ac45e0`.
- `setupCtrlLive` at `0x1ac59c4`; its disassembly references `words.txt`,
  `fllm_tokenizer.txt`, and `fllm_vocab.txt`.
- `createLiveTunaCallback`, with `ResultStableStrategy`, `ProfanityFilter`,
  `ValidWordDictionary`, and `OutputForm` parameters in its exported signature.
- `TunaResultEmitter` at `0x1ad37b0`, whose signature includes `SpaceStrategy`,
  `BackspaceStrategy`, `SwipeupStrategy`, and `PinchStrategy`.
- Explicit-space configuration checks inside that constructor: explicit space
  cannot coexist with space-processing level or space-shift mapping. This
  proves distinct configured handling exists; it does not identify the active
  strategy or give the insertion rule.
- Handwriting-specific resource registrations under
  `speech_pytorch_edge_models/tree/resources/emg_handwriting/`, including
  `nnlm.pt`, `words.txt`, `valid_llm_words.txt`, `kaldi.json`,
  `kaldi_cascade.json`, `symbol_emg_weights*.txt`, and `confusion_matrix*.txt`.
- Handwriting call sites for confusion-matrix readjustment, stable-result
  handling, reset-text/reset-decoder, and loading decoder resources for
  protocol version 2.

The files above are resource references, not recovered model files. The same
library also contains speech and other text systems: generic beam-search,
whitespace-splitting, or ASR strings alone are not handwriting evidence. In
particular, the discovered `space_split` log must not be used as proof of the
handwriting segmentation algorithm.

`libarmerged.so` separately includes a 100-class greedy decoder and richer
pipeline factory variants. The presence of both reinforces the need to identify
the actual selected factory rather than claiming every handwriting session
uses the richest available path.

## What our saved phrase establishes

Offline replay of `mac-handwriting-writing-2.jsonl`:

| Measurement | Result |
| --- | --- |
| Labeled phrase | `this is wild` |
| Our greedy output | `thisiswild.` |
| Samples | 249 |
| Missing sequence numbers | 0 |
| Class 88 wins | 0 frames; highest probability 0.148748, best rank 2 |
| Class 96 wins | 0 frames; highest probability approximately 1.37e-10 |
| Class 87 wins | 3 frames, confined to start/end regions |

The text decoder uses per-frame argmax, CTC repeat collapse and explicit
space classes. It discards alternatives for text emission and ignores class
87. There is no dictionary, language model, or automatic word segmentation.

No space token wins in this capture, so the current decoder cannot emit its
word spaces. This rules out a downstream dashboard rendering omission for this
sample. It does not prove that the official glasses saw identical distributions,
or that all spacing differences are caused by language modeling. Weak alternative
scores, different stream/configuration choices, and control-class interpretation
remain relevant. Class 87 is not a per-word separator in this example. Arbitrary
blank-duration thresholds remain unsupported.

## Capture needed to finish the official-path comparison

An Android phone controller/HCI trace observes the phone's Bluetooth links. It
does not directly capture the independent glasses-to-band link. Phone-side
instrumentation is useful only if it exposes mirrored inference, remote-device
configuration, decoder callbacks, or suitable diagnostics. Otherwise this needs
glasses-side diagnostic/host-controller access or another validated observation
point on that link. No such endpoint was established in this pass; ADB listed
no connected devices.

For the next coordinated capture:

1. Record firmware/app versions and start logging before opening the glasses'
   tutorial. Preserve requests, acknowledgements, stream flags, configuration
   changes, and pipeline-start/change metadata.
2. Label mode entry, the beginning/end of writing, visible text revisions,
   and mode exit. Capture the displayed result, including when spaces appear.
3. Record full score vectors with sequence/timing and any decoder edits. Run
   the existing greedy decoder offline against the *same* official-session
   input if that input can be recovered.
4. Compare `this is wild`, ambiguous segmentation (`a part` / `apart`), and
   a made-up word. Separately vary horizontal separation and time between
   words. This distinguishes language-dependent segmentation from spatial,
   temporal, or explicit-control signals without inventing a pause rule.
5. Repeat in messaging compose without sending a message. Capture shutdown,
   final text commit, and the next ordinary gesture session.

If spaces appear in decoder edits while the same score frames never prefer a
space, the difference is downstream decoding. If input distributions or mode
settings differ, investigate those before replacing our decoder. A production
decoder may also revise earlier text; the dashboard would need edit/replacement
support rather than only appending characters.

## Local evidence

Ignored working evidence: `captures/handwriting-lifecycle-20261019/` contains
`symbols.json`, `native-xrefs.json`, `native-disassembly.txt`,
`native-schema.json`, `schema.txt`, `dex-lifecycle.txt`, `activation.txt`,
`decoder-strings.txt`, and `spacing-analysis.json`. Native evidence comes from
the saved 294 split APK; DEX schema/call-site evidence is from the saved 292
base APK and is labeled accordingly. Session capture limitations are recorded
in `captures/handwriting-20261019/summary.json`.

No decoder behavior, band setting, or glasses setting was changed during this
investigation. Offline replay checked the actual stored scores and sequence
continuity. The official glasses lifecycle remains a partially reconstructed
path, not a verified wire trace.

## Glasses trial: October 19, 23:00–23:01 IST

The user enabled the data-sharing option required for early access, restoring
access to handwriting. In the subsequent glasses trial, the requested phrase
`this is wild` displayed as **`This is wild`**, according to the user.
This confirms spaces and initial capitalization for this trial, but is not a
paired comparison of the same inference samples with our decoder.

Private evidence is in `captures/glasses-handwriting-20261019/`:
`trial-logcat.txt`, `trial-start.json`, `trial-result.json`, and the
`after-assistant_log_*.txt` snapshots. The PID-filtered Android log covers the
trial and shows the glasses in CONNECTED state. Neither that log nor the
assistant-log lines for the trial contain handwriting, EmgInference, or the
reported phrase. Earlier initialization reports `sgrhandwritingservice binder
ready` and `logHandwritingString_=false`; those do not establish participation
in this particular trial.

The log also records 12 skipped channel-open attempts for service 11014 after
repeated failures. Its role has not been identified, so it cannot yet be blamed
for absent handwriting telemetry. Frida attachment attempts timed out before
the trial; the successful trial recording was ordinary app logging, not a
plaintext packet capture. Recording was stopped after the user's completion
report. No band mode or decoder settings were changed for this trial.

Conclusion: ordinary phone logs did not expose the glasses handwriting packet
stream or decoder output. This does not prove that no relevant traffic reaches
the phone. Next investigate the glasses diagnostic/remote-log channel and the
identity of service 11014 before asking for another handwriting trial.

## Diagnostic transport investigation (23:03–23:09 IST)

Analysis used the installed **294.1.0.25.165** base APK, pulled to
`captures/glasses-handwriting-20261019/base.apk`, and the saved 294 native split.

- **Service 11014 is the assistant Warp transport.** In
  `libxplat_air_core_connection_warp_assistant_warp_node_factoryAndroid.so`,
  `AssistantWarpNodeFactory::make` (ELF VA `0x2f24`) loads `11014` into `w1` at
  `0x3004` before calling the PLT entry at `0x3460`. Its relocation resolves to
  `meta::warp::TransportFactoryDevice::makeDeviceConnectionTransport`.
  This identifies the transport, not its complete payload inventory. There is
  no evidence that it is a dedicated handwriting or diagnostic channel.
- **Glasses report requests use DataX channel 7006.** Current DEX class
  `WearableBugReportDataXFeatureClient$triggerBugReport$2$1$1.invokeSuspend`
  opens channel 7006 and serializes `com.meta.wearable.bugreporter.RequestBugReport`.
  Fields populated include session UUID, description, caller `Meta AI`, caller
  UID, and metadata including category. This is distinct from the neural-band
  `com.oculus.wearableinputservice.BugReportReq` protocol.
- A successful read-only Java heap inspection found a live
  `SmartGlassesDeviceClient`, implementation value 4, DataX client `X.EBn`,
  and received-file callback `X.ECT`. Thus the report client exists at runtime,
  not only as unused APK code.
- Returned files use the `bugreport` namespace and an Airship/ShipX transfer
  client. `X.EC4.acceptCompletedTransfer` receives the file path.
  The `X.ECT.BRB` callback includes report processing and upload paths.
  Calling the normal bug-report UI/backend without isolating that callback
  must not be described as local-only collection.

A scratch local collection prototype installed request-UUID-scoped interception
at the transfer callback and upload callback, then intended to request a report
through the existing glasses client. **It did not reach the request-dispatched
stage.** Attachment timed out; after restarting the instrumentation server,
script loading lost the connection while the app exited. `report-events.jsonl`
is empty, no glasses report bundle was retrieved, and no report submission was
performed by the investigator. The prototype is unvalidated and is not a
supported capture tool.

Crash-buffer evidence records SIGSEGVs during these instrumentation attempts
(including a null dereference at address `0x320` on the earlier process and
an `IOScheduler-dup` crash on the later process). The precise cause is not yet
established. The app was relaunched afterward and phone Bluetooth remained on.
No band/model configuration or pairing changes were made.

Evidence: `diagnostic-dex.txt`, `focus-dex.txt`, `report-classes.txt`,
`native-diagnostics.txt`, `service11014.txt`, and `instrumentation-crash.txt`
in the private capture directory. Further progress requires stabilizing the
instrumentation or finding a verified built-in local export; another handwriting
trial alone will not resolve this. A glasses report, if obtainable, still may
omit raw inference packets or redact decoded text.

## Successful local glasses collection (23:32–23:34 IST)

The earlier instrumentation blocker was worked around by using a matching
Frida 17.24.3 client/server and spawning the app under instrumentation, rather
than attaching to its existing process. Java method replacement was avoided.
This is a successful workaround, not a diagnosis of the original crashes.
The tooling is isolated in the ignored capture directory; the project's
original Python environment was not upgraded.

The existing `SmartGlassesDeviceClient.onReceivedDeviceBugReportCallback` was
retained and temporarily set to null before requesting the report. Static
inspection of `X.EBu.BKf` shows that this callback is the handoff to `X.ECT`'s
processing/upload path, and that transfer cleanup continues when it is null.
The glasses accepted the request at 23:32:41.434, finished generation at
23:33:18.143, and completed transfer at 23:33:49.850. The returned archive
`glasses-report.zip` is **4,534,609 bytes** and passed a ZIP CRC check.
The report was copied locally, and the specific generated phone-side copy
was removed after verification. An in-process callback restoration RPC did
not return; the app was stopped and relaunched to discard the temporary
in-memory change. No report-submission API was invoked. This is not a claim
that the normally connected Meta app sends no routine analytics.

The local request used a fresh session UUID and no real submitted-report ID.
The app's diagnostic session logs show `shareData=false`, `flytrapId=null`,
and `submitTimeStampMs=null` in its session record. Bluetooth transfer worked;
Wi-Fi Direct failed with `WifiVpnEnabledException`. The VPN was not changed.

### Evidence in the returned bundle

- `dumpstate/bugreport-greatwhite-...txt` is a glasses Android dump, not a phone
  dump. `sgrhandwritingservice` is hosted by PID 1130; clients include the OOBE
  tutorial app (PID 3580) and another client PID 286.
- The EMG service reports `Topology : DIRECT_CONNECTION` and one connected
  device channel. This confirms the direct topology at collection time.
- Its **idle** last stream RPC has `RawInference=0`, `PipelineEvent=0`,
  `Uniband=1`, `Gestures=1`, `Quaternion=1`, `BatteryUpdates=1`,
  `DetectorUpdate=1`, and `DeviceState=1`. This must not be presented as the
  active handwriting subscription.
- Handwriting state history retains transitions at 23:00:24.285,
  23:00:43.669, 23:00:44.213, and 23:00:51.106, around the user's trial.
  Individual historical state values are blank in this dump; current state
  is 2 (idle). The phrase itself was not recovered.
- `mobileconfig/current_mc_values.json` records
  `hn_emg_handwriting.autocorrect_decoder`, `autocorrect`, `autocomplete`,
  `autosuggest`, and `word_suggestions` as true. `use_splmx_autocorrect` is
  false; `use_splmx_autocorrect_en_gb` is true. These are configuration values,
  not proof of which locale-dependent branch executed during the trial.
  Other similarly named rollout/settings flags differ, so a single generic
  `handwriting=false` flag must not be interpreted as the feature being absent.
- `emg/input_events` includes decoded gesture IDs, locations, sequence IDs,
  and timestamps. Its `gestureReceived.data` values are memory addresses,
  **not captured packet bytes**.
- The native dump's BTSNOOP_LOG_SUMMARY was converted with AOSP's
  [btsnooz decoder](https://android.googlesource.com/platform/packages/modules/Bluetooth/+/refs/heads/main/system/tools/scripts/btsnooz.py)
  into a valid `glasses-btsnoop.log`: 13,377 records, including 9,911 ACL
  packets. **6,162 records are truncated**; ACL records on most handles retain
  at most 15 bytes including HCI/L2CAP headers. Several identifiable links are
  to the phone. This is not yet an identified, full-payload band capture.
  Reconstructed timestamps also do not reliably align with the report clock;
  trial coverage must not be claimed from them.

The bundle supplies real glasses-side evidence supporting richer host text
processing, but does not yet reveal the exact space-insertion rule, full
active-handwriting RPC sequence, or usable character-score payloads. The next
comparison is an active-handwriting snapshot collected immediately after a
labeled phrase, with the handwriting screen left open.

Private evidence and scripts remain in
`captures/glasses-handwriting-20261019/`; `report-provenance.json` records the
archive hash and original phone path. `report-inventory.json` lists members.

## Active handwriting capture — October 20, 00:12–00:15 IST

The user opened the glasses handwriting screen, wrote the requested phrase,
and left it open for collection. The phone app had independently updated to
**295.0.0.37.164** (code 969502540). Its new APK was pulled and the received-file
callback path rechecked before collection: `X.AR1.BJz` conditionally invokes
`onReceivedDeviceBugReportCallback` (`X.AR2`), whose live implementation is
`X.ARM`; the DataX client is now `X.ADi`. Clearing the named callback still
prevents the normal report processing/upload handoff. No Java methods were
patched. Spawning under Frida 17.24.3 worked again.

The glasses accepted the request at **00:13:36.791**, completed generation at
**00:14:43.232**, and transferred a **4,632,740-byte** ZIP. It passed ZIP CRC
verification and was copied to the Mac. After transfer, the generated phone
copy was removed and the app restarted to restore its ordinary callbacks.
No report-submission API was invoked. Capture evidence lives under
`captures/glasses-handwriting-20261019/active-trial-20261020/`.

### Confirmed active behavior

| Observation | Idle capture | Active capture |
| --- | --- | --- |
| RawInference subscription | 0 | **1** |
| PipelineEvent subscription | 0 | 0 |
| Uniband subscription | 1 | 1 |
| Gestures subscription | 1 | 1 |
| Quaternion subscription | 1 | 1 |
| BatteryUpdates / DetectorUpdate / DeviceState | 1 / 1 / 1 | 1 / 1 / 1 |

`RawInference` is the only changed field in the printed last-stream-RPC
summaries. These are snapshots of the last requested state, not complete wire
transcripts. In particular, the glasses do not show PipelineEvent enabled in
this snapshot, although our dashboard uses it.

The glasses state log records `DEVICE_ACTIVE -> DEVICE_HANDWRITING_CC` at
**00:12:02.003**, and the active dump still reports `DEVICE_HANDWRITING_CC`.
This is now runtime evidence of the official mode, beyond the APK strings.

The glasses runtime emits `SgrHandwritingService.cpp` inference and handwriting
metadata and calls into `xplat/emg/text/CtrlLiveCallbacks.cpp` and
`engine/EncoderDecoderSyncFactory.cpp`. It receives `AppEventType::SET_TEXT_BUFFER`,
processes selection updates, finalizes the current decoder result, and resets
with the edited buffer. At 00:13:20.587 it logs selection `8|4|0` with reset
payload length 8; at 00:13:21.639 it logs selection `12|0|0` with reset payload
length 12. The text buffers are explicitly redacted as `***|***|***`; their
lengths do not establish the actual recognized sentence. This confirms a
stateful glasses-side decoding/editing path, not merely a transcript renderer.

Across the dump, 736 distinct inference metadata records span sequence
7632–8368. The median timestamp increment between consecutive sequence numbers
is **156,250 microseconds**, consistent with **6.4 Hz**, matching our observed
band inference cadence. The last numeric metadata value is 99 for 732 records
and 87 for four; these agree with known class IDs but the metadata field's
meaning has not been independently reconstructed from the glasses binary.
The handwritten letter sequence and full 100-class log-probability vectors
were not recovered. The retained per-inference log window starts at 00:12:38,
after mode entry, and predominantly covers the screen being left open.

The literal phrase `this is wild` is absent from the dump. Consequently this
capture confirms the official mode, raw-inference subscription, cadence, and
stateful host decoder, but **does not yet determine the space-insertion rule**
or recover the exact activation and shutdown packet sequence. No dashboard
behavior was changed based on these incomplete decoder observations.

Machine-readable comparison: `comparison.json`; runtime evidence:
`runtime-handwriting.json`, `handwriting-hits.json`, `glasses-dumpstate.txt`;
version-295 callback disassembly: `report295.txt`; archive provenance:
`report-provenance.json`.
