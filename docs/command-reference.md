# Referência de comandos da câmera

Todos os comandos que a interface web da câmera envia para `/cmdparse`: 69 ao todo, extraídos do JavaScript e dos scripts embutidos da interface em 2026-10-01. ✓ marca os comandos já chamados na câmera; os demais estão descritos como a interface os usa. Para o essencial, comece por [camera.md](camera.md).

## Requisição

```
POST http://192.168.50.205/cmdparse
Content-Type: application/x-www-form-urlencoded;charset=utf-8

ReqUserName=<usuário em base64>&ReqUserPwd=<senha em base64>&CmdData=<JSON>
```

`CmdData` leva `Cmd`, mais `wCmdId` quando a tabela lista um, mais `Content` quando a tabela lista campos:

```json
{"Cmd": "ReqGetSysBasePara", "wCmdId": 40001083}
{"Cmd": "ReqPresetCtrl", "Content": {"PresetCmd": "Call", "PresetID": 34, "PresetName": ""}}
```

Sem um `wCmdId` listado, a câmera responde `200` com o corpo vazio.

## Resposta

```json
{"wCmdId": 40002083, "Cmd": "AswGetSysBasePara", "Content": {"nResult": 0, "SysBasePara": {"…": "…"}}}
```

`Cmd` troca o prefixo `Req` por `Asw`, `wCmdId` volta 1000 maior e `nResult` 0 significa sucesso. Os campos aparecem achatados dentro de `{}` onde se aninham: `NetBasePara{wSvrHTTPPort, …}` significa `"NetBasePara": {"wSvrHTTPPort": …}`.

⚠ marca comandos que podem atrapalhar o auditório, que depende desta câmera para filmar eventos. Não os envie sem acordo com quem opera a câmera.

## Sessão

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqHttpLogin` ✓ | — | `UserName, Userpwd` | `UserName`, `Userpwd` em base64. `nResult` -55: aceito, senha padrão; -56: recusado |
| `ReqHttpLogout` | — | — |  |

## Usuários

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqGetUserList` | 40001011 | — | Devolve `UserList.User` |
| `ReqModifyUser` | 40001012 | `eModifyType, User{bValid, Name, Pswd, eLevel, dwPower, dwPowerExt}, OldPswd` | `eModifyType`: 1 adiciona, 2 apaga, 3 troca a senha (`Pswd` nova, `OldPswd` antiga, ambas em base64), 4 troca as permissões. ⚠ Pode deixar todo mundo sem acesso |

## PTZ e presets

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqPtzCtrl` ✓ | — | `PtzCmd, ParamH, ParamV` | Move até `Stop`; `ParamH`/`ParamV` são velocidades. `PtzCmd`: `Up` `Down` `Left` `Right` `LeftUp` `LeftDown` `RightUp` `RightDown` `ZoomTele` `ZoomWide` `ZoomStop` `FocusNear` `FocusFar` `FocusStop` `IrisOpen` `IrisClose` `Stop` |
| `ReqPresetCtrl` ✓ | — | `PresetCmd, PresetID, PresetName` | `PresetCmd`: `Call`, `Set`, `Del`. Envie o nome do preset junto com `Del` |
| `ReqGetPreset` ✓ | — | — | Devolve `PresetInfo`: `PresetID`, `PresetName` |
| `ReqGetPowerOnAction` | — | — |  |
| `ReqScanningCtrl` | — | `ScanningCmd, ScanningID, ScanningName, SpeedValue` | `ScanningCmd`: `Start`, `End`, `Run`, `Del` |
| `ReqAutoScanningCtrl` | — | `Speed` |  |
| `ReqGetScanning` | — | — |  |
| `ReqTrajectoryCtrl` | — | `TrajectoryCmd, TrajectoryID, TrajectoryName` |  |
| `ReqGetTrajectory` | — | — |  |
| `ReqGetCruise` | — | — |  |
| `ReqSetOSDMenu` | — | `OSDCmd` |  |

## Imagem e codificação

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqGetVideoParam` ✓ | 40001089 | `ChanNum` |  |
| `ReqSetVideoParam` | 40001090 | `ChanNum, VideoParam` |  |
| `ReqGetCodeParam` | 40001091 | `ChanNum` |  |
| `ReqSetCodeParam` | 40001092 | `ChanNum, CodeParam{stMainStreamParam{eStreamType, eCodeFormat, nMainWidth, nMainHeight, dwFps, FrmRate, BitRateMode, BitRate, IFrmInterval, ucRateSmoothing}, stSubStramParam{bSubSteam, eStreamType, eCodeFormat, nSubWidth, nSubHeight, dwFps, FrmRate, BitRateMode, BitRate, IFrmInterval, ucRateSmoothing}, stThrdStramParam{bSubSteam, eStreamType, eCodeFormat, nThrdWidth, nThrdHeight, dwFps, FrmRate, BitRateMode, BitRate, IFrmInterval, ucRateSmoothing}, bROIEnable, usROI_X, usROI_Y, usROI_W, usROI_H, bSubROIEnable, usSubROI_X, usSubROI_Y, usSubROI_W, usSubROI_H, bThrdROIEnable, usThrdROI_X, usThrdROI_Y, usThrdROI_W, usThrdROI_H}` |  |
| `ReqGetVOMode` | — | — |  |
| `ReqGetVOModeList` | — | — |  |
| `ReqSetVOMode` | — | `VOMode{Name}` |  |
| `ReqSetDisplayMode` | — | — |  |

## Sobreposições e máscaras de privacidade

| Comando | `wCmdId` | `Content` | Observações |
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

## Áudio

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqGetAudioPara` | 40001071 | — |  |
| `ReqSetAudioPara` | 40001070 | `AudioPara{bDisableAudio, eInType, eEncType, eCodeRate, eAudSampleRate, cInVol, cOutVol}` |  |

## Rede e streaming

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqGetNetBasePara` ✓ | 40001077 | — |  |
| `ReqSetNetBasePara` | 40001076 | `NetBasePara{wSvrTCPPort, wSvrUDPPort, wSvrHTTPPort, wSvrRTSPPort, wViscaPort, wOnvifPort, eTransQoS}` | ⚠ Muda as portas dos serviços; um valor errado deixa a câmera inacessível |
| `ReqGetWiredNetPara` | 40001075 | — |  |
| `ReqSetWiredNetPara` | 40001074 | `WiredNetPara{DeviceSerial, eIPMode, eIPVer, NetMAC, IpAddr, NetMask, GateWayIp, DnsSvrIpFirst, DnsSvrIpSecond}` | ⚠ Muda a configuração de IP; um valor errado deixa a câmera inacessível |
| `ReqGetRtspUrl` ✓ | — | — | Devolve `RTSPServer0.Url` (principal), `RTSPServer1.Url` (sub) |
| `ReqGetRtmp` | — | — |  |
| `ReqSetRtmp` | — | `RTMPServer0{Enable, Streamtype, Url, Token}, RTMPServer1{Enable, Streamtype, Url, Token}` |  |
| `ReqGetSrt` | — | — |  |
| `ReqSetSrt` | — | `mode, NetParam` |  |
| `ReqGetIpFilterInfo` | 40001061 | — |  |
| `ReqSetIpFilterInfo` | 40001062 | `stIpFilterCfg{chIpListTpye, stBlackIpListCfg, stWhiteIpListCfg}` | ⚠ Listas de permissão e bloqueio; pode deixar clientes sem acesso |
| `ReqGetGB28181Set` | 40001116 | — |  |
| `ReqSetGB28181Set` | 40001115 | `bEnable, cServerIP, usServerPort, cServerID, usClientPort, cDevSysName, cDevType, cDeviceID, cCivilCode, cAlarmID, ucAlarmPriority, unRegTimeInterval, unBeatTime, unBeatTimeOutNum, cAutUserName, cUserName, cUserPsw, cPositionInfo, dLongitude, dLatitude` |  |
| `ReqGet8021x` | — | — |  |
| `ReqSet8021x` | — | `Enable, ProtocolType, Version, cUserName, cPassword` | ⚠ Autenticação de rede; pode desconectar a câmera |

## Detecção de movimento

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqGetMoveDetection` | — | — |  |
| `ReqSetMoveDetection` | — | `Enable, Sensitivity, AlarmTime, Output1, Output2, PTZAction{PTZEnable, ActionType, ActionID, ActionName}` |  |

## Porta serial

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqGetComPara` | 40001073 | `ComNum` |  |
| `ReqSetComPara` | 40001072 | `ComNum, ComPara{eBaudRate, eDataBits, eStopBits, eParityCheck, eComUseType, ePTZProtocol, cPTZAddr}` |  |

## Sistema

| Comando | `wCmdId` | `Content` | Observações |
|---|---|---|---|
| `ReqGetDevInfo` | 40001014 | — |  |
| `ReqGetDevEnableInfo` ✓ | — | — |  |
| `ReqGetSysBasePara` ✓ | 40001083 | — |  |
| `ReqSetSysBasePara` | 40001082 | `SysBasePara{DeviceName, DeviceSerial, eLanguage, eVidStd}` |  |
| `ReqGetSysTimeSet` | 40001066 | — |  |
| `ReqSetSysTimeSet` | 40001065 | `LocalTime{Year, Month, Day, Hour, Minute, Second}` ou `TimeSet{eDateMode, eTimeMode, eTimeZone, LocalTime{Year, Month, Day, Hour, Minute, Second}, NTPSet{bEnable, chTimeServerAddr, nTimeServerPort, nUpdataTime}, DSTSet{bEnable, DSTType, DSTTimeBegin, DSTTimeEnd}}` |  |
| `ReqGetAutoRebootSet` | 40001084 | — |  |
| `ReqSetAutoRebootSet` | 40001085 | `stAutoRebootCfg{eAutoRebootType, nRebootDay, nRebootHour, nRebootMin}` | ⚠ Agenda reinicializações |
| `ReqSetManualRebootSet` | 40001086 | — | ⚠ Reinicia a câmera |
| `ReqSetDefaultParam` | 40001093 | `ChanNum, eDefaultParamCfg` | ⚠ Restaura as configurações padrão |
| `ReqStorageCfgGet` | 40001125 | `eMonBlockType` |  |
| `ReqStorageCfgSet` | 40001124 | `byEnable, eMonBlockType` |  |
| `ReqUpdateFile` | — | `FileType, FileSize` | ⚠ Inicia uma atualização de firmware |
| `ReqGetUpdateStatus` | — | — |  |
| `ReqSysLog` | 30001013 | `Page, PageNum, OperateType, SysLogFilter{UserName, StartTime, EndTime, eMessageType}` |  |
| `ReqDelSysLog` | 40001094 | — | ⚠ Apaga o log de operações |
