# Camera command reference

Every command the camera's web UI sends to `/cmdparse`: 69 in all, extracted from the UI's JavaScript and inline scripts on 2026-10-01. ✓ marks commands that have been called against the camera; the rest are described as the UI uses them. For the essentials, start with [camera.md](camera.md).

## Request

```
POST http://192.168.50.205/cmdparse
Content-Type: application/x-www-form-urlencoded;charset=utf-8

ReqUserName=<base64 user>&ReqUserPwd=<base64 password>&CmdData=<JSON>
```

`CmdData` carries `Cmd`, plus `wCmdId` when the table lists one, plus `Content` when the table lists fields:

```json
{"Cmd": "ReqGetSysBasePara", "wCmdId": 40001083}
{"Cmd": "ReqPresetCtrl", "Content": {"PresetCmd": "Call", "PresetID": 34, "PresetName": ""}}
```

Leave out a listed `wCmdId` and the camera answers `200` with an empty body.

## Reply

```json
{"wCmdId": 40002083, "Cmd": "AswGetSysBasePara", "Content": {"nResult": 0, "SysBasePara": {"…": "…"}}}
```

`Cmd` swaps the `Req` prefix for `Asw`, `wCmdId` comes back 1000 higher, and `nResult` 0 means success. Fields are listed flat inside `{}` where they nest: `NetBasePara{wSvrHTTPPort, …}` means `"NetBasePara": {"wSvrHTTPPort": …}`.

⚠ marks commands that can disrupt the auditorium, which relies on this camera to film events. Don't send them without agreement from whoever runs the camera.

## Session

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqHttpLogin` ✓ | — | `UserName, Userpwd` | `UserName`, `Userpwd` base64. `nResult` -55: accepted, default password; -56: rejected |
| `ReqHttpLogout` | — | — |  |

## Users

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqGetUserList` | 40001011 | — | Returns `UserList.User` |
| `ReqModifyUser` | 40001012 | `eModifyType, User{bValid, Name, Pswd, eLevel, dwPower, dwPowerExt}, OldPswd` | `eModifyType`: 1 add, 2 delete, 3 change password (`Pswd` new, `OldPswd` old, both base64), 4 change permissions. ⚠ Can lock everyone out |

## PTZ and presets

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqPtzCtrl` ✓ | — | `PtzCmd, ParamH, ParamV` | Moves until `Stop`; `ParamH`/`ParamV` are speeds. `PtzCmd`: `Up` `Down` `Left` `Right` `LeftUp` `LeftDown` `RightUp` `RightDown` `ZoomTele` `ZoomWide` `ZoomStop` `FocusNear` `FocusFar` `FocusStop` `IrisOpen` `IrisClose` `Stop` |
| `ReqPresetCtrl` ✓ | — | `PresetCmd, PresetID, PresetName` | `PresetCmd`: `Call`, `Set`, `Del`. Send the preset's name with `Del` |
| `ReqGetPreset` ✓ | — | — | Returns `PresetInfo`: `PresetID`, `PresetName` |
| `ReqGetPowerOnAction` | — | — |  |
| `ReqScanningCtrl` | — | `ScanningCmd, ScanningID, ScanningName, SpeedValue` | `ScanningCmd`: `Start`, `End`, `Run`, `Del` |
| `ReqAutoScanningCtrl` | — | `Speed` |  |
| `ReqGetScanning` | — | — |  |
| `ReqTrajectoryCtrl` | — | `TrajectoryCmd, TrajectoryID, TrajectoryName` |  |
| `ReqGetTrajectory` | — | — |  |
| `ReqGetCruise` | — | — |  |
| `ReqSetOSDMenu` | — | `OSDCmd` |  |

## Image and encoding

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqGetVideoParam` ✓ | 40001089 | `ChanNum` |  |
| `ReqSetVideoParam` | 40001090 | `ChanNum, VideoParam` |  |
| `ReqGetCodeParam` | 40001091 | `ChanNum` |  |
| `ReqSetCodeParam` | 40001092 | `ChanNum, CodeParam{stMainStreamParam{eStreamType, eCodeFormat, nMainWidth, nMainHeight, dwFps, FrmRate, BitRateMode, BitRate, IFrmInterval, ucRateSmoothing}, stSubStramParam{bSubSteam, eStreamType, eCodeFormat, nSubWidth, nSubHeight, dwFps, FrmRate, BitRateMode, BitRate, IFrmInterval, ucRateSmoothing}, stThrdStramParam{bSubSteam, eStreamType, eCodeFormat, nThrdWidth, nThrdHeight, dwFps, FrmRate, BitRateMode, BitRate, IFrmInterval, ucRateSmoothing}, bROIEnable, usROI_X, usROI_Y, usROI_W, usROI_H, bSubROIEnable, usSubROI_X, usSubROI_Y, usSubROI_W, usSubROI_H, bThrdROIEnable, usThrdROI_X, usThrdROI_Y, usThrdROI_W, usThrdROI_H}` |  |
| `ReqGetVOMode` | — | — |  |
| `ReqGetVOModeList` | — | — |  |
| `ReqSetVOMode` | — | `VOMode{Name}` |  |
| `ReqSetDisplayMode` | — | — |  |

## Overlays and privacy masks

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqGetLogoOverlayPara` | — | — |  |
| `ReqSetLogoOverlaySet` | — | `LogoPara{ucTransparency}` |  |
| `ReqGetOverlayRegionSet` | 40001049 | `ChanNum` |  |
| `ReqSetOverlayRegionSet` | 40001050 | `ChanNum, stOverlayRegionCfg` |  |
| `ReqGetCoverRegion` | — | — |  |
| `ReqAddCoverRegion` | — | `CoverRegionInfo{RegionId, RegionTitle, RegionColor}` |  |
| `ReqUpdateCoverRegionSet` | — | `CoverRegionInfo{RegionId, RegionTitle, RegionColor}` |  |
| `ReqDelCoverRegion` | — | `RegionId` |  |
| `ReqGotoCoverRegion` | — | `RegionId` |  |

## Audio

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqGetAudioPara` | 40001071 | — |  |
| `ReqSetAudioPara` | 40001070 | `AudioPara{bDisableAudio, eInType, eEncType, eCodeRate, eAudSampleRate, cInVol, cOutVol}` |  |

## Network and streaming

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqGetNetBasePara` ✓ | 40001077 | — |  |
| `ReqSetNetBasePara` | 40001076 | `NetBasePara{wSvrTCPPort, wSvrUDPPort, wSvrHTTPPort, wSvrRTSPPort, wViscaPort, wOnvifPort, eTransQoS}` | ⚠ Changes the service ports; a wrong value makes the camera unreachable |
| `ReqGetWiredNetPara` | 40001075 | — |  |
| `ReqSetWiredNetPara` | 40001074 | `WiredNetPara{DeviceSerial, eIPMode, eIPVer, NetMAC, IpAddr, NetMask, GateWayIp, DnsSvrIpFirst, DnsSvrIpSecond}` | ⚠ Changes the IP settings; a wrong value makes the camera unreachable |
| `ReqGetRtspUrl` ✓ | — | — | Returns `RTSPServer0.Url` (main), `RTSPServer1.Url` (sub) |
| `ReqGetRtmp` | — | — |  |
| `ReqSetRtmp` | — | `RTMPServer0{Enable, Streamtype, Url, Token}, RTMPServer1{Enable, Streamtype, Url, Token}` |  |
| `ReqGetSrt` | — | — |  |
| `ReqSetSrt` | — | `mode, NetParam` |  |
| `ReqGetIpFilterInfo` | 40001061 | — |  |
| `ReqSetIpFilterInfo` | 40001062 | `stIpFilterCfg{chIpListTpye, stBlackIpListCfg, stWhiteIpListCfg}` | ⚠ Allow and deny lists; can lock clients out |
| `ReqGetGB28181Set` | 40001116 | — |  |
| `ReqSetGB28181Set` | 40001115 | `bEnable, cServerIP, usServerPort, cServerID, usClientPort, cDevSysName, cDevType, cDeviceID, cCivilCode, cAlarmID, ucAlarmPriority, unRegTimeInterval, unBeatTime, unBeatTimeOutNum, cAutUserName, cUserName, cUserPsw, cPositionInfo, dLongitude, dLatitude` |  |
| `ReqGet8021x` | — | — |  |
| `ReqSet8021x` | — | `Enable, ProtocolType, Version, cUserName, cPassword` | ⚠ Network authentication; can cut the camera off |

## Motion detection

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqGetMoveDetection` | — | — |  |
| `ReqSetMoveDetection` | — | `Enable, Sensitivity, AlarmTime, Output1, Output2, PTZAction{PTZEnable, ActionType, ActionID, ActionName}` |  |

## Serial port

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqGetComPara` | 40001073 | `ComNum` |  |
| `ReqSetComPara` | 40001072 | `ComNum, ComPara{eBaudRate, eDataBits, eStopBits, eParityCheck, eComUseType, ePTZProtocol, cPTZAddr}` |  |

## System

| Command | `wCmdId` | `Content` | Notes |
|---|---|---|---|
| `ReqGetDevInfo` | 40001014 | — |  |
| `ReqGetDevEnableInfo` ✓ | — | — |  |
| `ReqGetSysBasePara` ✓ | 40001083 | — |  |
| `ReqSetSysBasePara` | 40001082 | `SysBasePara{DeviceName, DeviceSerial, eLanguage, eVidStd}` |  |
| `ReqGetSysTimeSet` | 40001066 | — |  |
| `ReqSetSysTimeSet` | 40001065 | `LocalTime{Year, Month, Day, Hour, Minute, Second}` or `TimeSet{eDateMode, eTimeMode, eTimeZone, LocalTime{Year, Month, Day, Hour, Minute, Second}, NTPSet{bEnable, chTimeServerAddr, nTimeServerPort, nUpdataTime}, DSTSet{bEnable, DSTType, DSTTimeBegin, DSTTimeEnd}}` |  |
| `ReqGetAutoRebootSet` | 40001084 | — |  |
| `ReqSetAutoRebootSet` | 40001085 | `stAutoRebootCfg{eAutoRebootType, nRebootDay, nRebootHour, nRebootMin}` | ⚠ Schedules reboots |
| `ReqSetManualRebootSet` | 40001086 | — | ⚠ Reboots the camera |
| `ReqSetDefaultParam` | 40001093 | `ChanNum, eDefaultParamCfg` | ⚠ Restores default settings |
| `ReqStorageCfgGet` | 40001125 | `eMonBlockType` |  |
| `ReqStorageCfgSet` | 40001124 | `byEnable, eMonBlockType` |  |
| `ReqUpdateFile` | — | `FileType, FileSize` | ⚠ Starts a firmware upgrade |
| `ReqGetUpdateStatus` | — | — |  |
| `ReqSysLog` | 30001013 | `Page, PageNum, OperateType, SysLogFilter{UserName, StartTime, EndTime, eMessageType}` |  |
| `ReqDelSysLog` | 40001094 | — | ⚠ Clears the operation log |
