# Module URLLC — Commandes et QoS `tc` (M4)

## Contenu

- `cmd_server.py` (`P5-23`) : serveur écho UDP.
- `cmd_client.py` (`P5-23`) : générateur de commandes UDP (100 octets / 10 ms, horloge monotone, export CSV).
- `tc_sandbox.sh` (`P5-7`) : prototype HTB + filtre IP dans un banc `veth`/`netns` isolé.
- `tc_apply.sh` (`P5-20`, `P5-35`) : script d'application QoS (`baseline | prio | clear | status`).

## Test local (loopback)

Terminal 1 :
```bash
python3 urllc/cmd_server.py --bind 127.0.0.1 --port 5005
```

Terminal 2 :
```bash
python3 urllc/cmd_client.py --target 127.0.0.1 --port 5005 --duration 60 --csv results/loopback_60s.csv
```

## Utilisation sur la maquette 5G (après mise en place de `salle_controle`, `P5-12`)

- **Côté salle de contrôle (`netns salle_controle`) :**
  ```bash
  sudo ip netns exec salle_controle python3 urllc/cmd_server.py --bind <IP_SALLE_CONTROLE> --port 5005
  ```
- **Côté UE grue (lier impérativement l'IP `10.46.x.x` du slice URLLC) :**
  ```bash
  python3 urllc/cmd_client.py --bind 10.46.0.2 --target <IP_SALLE_CONTROLE> --port 5005 --duration 60 --csv results/urllc_crane1.csv
  ```
