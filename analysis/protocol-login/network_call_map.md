# Core network function map

```mermaid
flowchart TD
  A[HTTP discovery or local list] --> B[DoTryConnectServer selects cluster and gate]
  B --> C[ConnectGate]
  C --> D[AsioUdpGateClient native rpc_handler]
  D --> E[start_game timeout 5]
  E --> F{mobilecommon.use_kcp}
  F -->|true| G[KcpClient native async_kcp_connection]
  F -->|false| H[TcpClient2 native async_connection]
  G --> I[native transport handshake]
  H --> J[channel_cb]
  I --> J
  J --> K{enforce_encryption}
  K -->|true| L[seed_request / session key branch unresolved]
  K -->|false| M[send_connect_server]
  L --> M
  M --> N[IGateService stub / rpc_channel.CallMethod]
  N --> O[length / method index / protobuf / converters / native write]
  O --> P[receive parser / IGateClient dispatch / Python callbacks]
  P --> Q[create_entity AccountAvatar]
  Q --> R[entity_message become_player]
  R --> S[AccountAvatar.login / TryLoginGame]
  S --> T[ServerProxy MessagePack / send_entity_message]
```

| Responsibility | Python anchor | Native anchor |
| --- | --- | --- |
| Connect | 76eb299e:1070; 2a773c5f:108; 4c8ea044:60; e5cb2af7:52 | async_kcp_connection.do_connect 011c746c |
| Disconnect | 2a773c5f:117; 76eb299e:9 | rpc_handler_wrapper.disconnect 011dfc1a; connection native cleanup |
| Request dispatch | 947ac97c:117 | dispatch_rpc_forward 011df4b0; gate rpc_service.dispatch_rpc 0123b794 |
| Connect send | 2a773c5f:241 | mb_gate_client.send_connect_server 01236ff4 |
| Entity request send | 947ac97c:128 | mb_gate_client.send_entity_message 012378b0 |
| Serialize/frame/send | Native gate calls | rpc_channel.CallMethod 0128a4cc; connection virtual write at vtable +0x80; socket sync_send 011c7c7c for handshake |
| Receive/dispatch | 2a773c5f callbacks | handle_data 01289ff0; parse 0128c2b0; on_request 0128a29c; queued call_method 0123b044 |
| Entity creation | 2a773c5f:371; f6cb771d:47 | mb_gate_client.create_entity 0123a77c; Python call helper 0123a858 |
| Promotion | 4e3a1e41:74; 70d9efcf:26 | generic entity_message 0123a9cc, IGateClient index 5 |
| Notification | 2a773c5f:459-469 | native IGateClient indices 8/9; not needed before genv.player |

Transport reliability, protobuf entity reliable flag and Python received_seq are different layers. Notify methods dereference genv.player; sending them during account bootstrap is premature. Combat notifications and local nonsync dispatch are outside this reconstruction.
