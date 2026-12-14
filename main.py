"""
Simple Ethernet switch simulator

(C) 2026, Bruno Quoitin (bruno.quoitin@umons.ac.be)
"""

import sys

from Switch import Switch
from simulator.Address import Address
from simulator.Global import Global
from simulator.Host import Host


SCENARIOS = {}

def register_scenario(name):
    def decorator(func):
        SCENARIOS[name] = func
        return func
    return decorator


@register_scenario("basic")
def scenario_basic():
    """Demonstrate learning, flooding, and unicast forwarding."""
    sw1 = Switch("SW1", num_ports=3)
    pc1 = Host("PC1", Address.from_string("00-12-34-56-78-9A"))
    pc2 = Host("PC2", Address.from_string("00-12-34-56-78-9B"))
    sw1.ports[0].connect(pc1.ports[0])
    sw1.ports[1].connect(pc2.ports[0])

    pc1.send(pc2.get_address(), "coucou PC2")
    sw1.table.dump()
    Global.advance_time(1)
    pc2.send(pc1.get_address(), "coucou PC1")
    sw1.table.dump()


@register_scenario("ageing")
def scenario_ageing():
    """Demonstrate learning, ageing expiration, and re-learning."""
    sw1 = Switch("SW1", num_ports=2)
    pc1 = Host("PC1", Address.next())
    pc2 = Host("PC2", Address.next())
    pc1.ports[0].connect(sw1.ports[0])
    pc2.ports[0].connect(sw1.ports[1])

    pc1.send(pc2.get_address())
    sw1.table.dump()
    Global.advance_time(15)
    pc2.send(pc1.get_address())
    sw1.table.dump()
    Global.advance_time(15)
    pc2.send(pc1.get_address())
    sw1.table.dump()


@register_scenario("extended-lan")
def extended_lan():
    """
    Topologie : PC1 -- SW1.0 | SW1.1 -- SW2.1 | SW2.0 -- PC2.

    Tables obtenues après les deux échanges :

    SW1 :                                   SW2 :
    Address            Port  Time          Address            Port  Time
    00-00-00-00-00-01     0     5          00-00-00-00-00-01     1     5
    00-00-00-00-00-02     1    20          00-00-00-00-00-02     0    20

    Comment elles ont été remplies :
        - t=0, PC1 -> PC2 : SW1 reçoit la trame sur le port 0 et apprend PC1
        sur ce port. PC2 est inconnu, donc FLOOD. SW2 reçoit la trame sur
        son port 1 (le lien vers SW1) et apprend PC1 sur le port 1, puis
        FLOOD, ce qui permet à la trame d'atteindre PC2.
        - t=15, PC2 -> PC1 : SW2 apprend PC2 sur le port 0. PC1 est connu,
        donc FORWARD vers le port 1. SW1 reçoit la trame sur le port 1,
        apprend PC2 sur ce port, puis fait FORWARD vers le port 0.

    Interprétation :
        - Un switch n'apprend que l'adresse source des trames reçues, associée
        au port d'arrivée. PC2 n'est pas branché sur SW1, mais SW1 l'associe
        au port 1 : ce port signifie « PC2 est derrière ce lien ». Le switch
        ne connaît pas la topologie, seulement la direction de chaque hôte.
        - Time = durée de vie restante (20 s par défaut). PC1 a été appris à
        t=0 : il lui reste 20 - 15 = 5 s. PC2 vient d'être appris à t=15 :
        il lui reste 20 s. Si PC1 n'émet rien d'ici 5 s, son entrée expire
        et la prochaine trame vers lui sera inondée.
        - Les switches n'apparaissent pas dans les tables : ils relaient les
        trames sans modifier l'adresse source et n'émettent rien eux-mêmes.
    """
    sw1 = Switch("SW1",num_ports = 4)
    sw2 = Switch("SW2",num_ports=4)
    pc1 = Host("PC1",Address.next())
    pc2 = Host("PC2",Address.next())
    pc1.ports[0].connect(sw1.ports[0])
    pc2.ports[0].connect(sw2.ports[0])
    sw1.ports[1].connect(sw2.ports[1])
    pc1.send(pc2.get_address())
    Global.advance_time(15)
    sw1.table.dump()
    sw2.table.dump()
    pc2.send(pc1.get_address())
    sw1.table.dump()
    sw2.table.dump()
@register_scenario("mobility")
def mobility():
    """
    Topologie (reprise d'extended-lan) : PC1 -- SW1.0 | SW1.1 -- SW2.1 | SW2.0 -- PC2.

    1) Remplissage : PC1 <-> PC2. SW1 associe PC1 au port 0 et PC2 au port 1.
       SW2 associe PC1 au port 1 et PC2 au port 0.

    2) Déplacement : PC2 est débranché de SW2.0 et rebranché sur SW2.2.
       Le switch n'est pas prévenu et sa table ne change pas.

    3) Trame "lost" (PC1 -> PC2 avant que PC2 ait réémis) :
       SW1 fait FORWARD vers SW2 (port 1), ce qui reste correct.
       SW2 croit toujours PC2 sur le port 0 et fait FORWARD vers ce port,
       où il n'y a plus personne. La trame est perdue sans message d'erreur
       (dernier log : "sends ... via port SW2.0"). Elle n'est pas inondée,
       car PC2 est « connu » : c'est l'entrée obsolète qui cause la perte.

    4) Résolution : PC2 envoie "im here" à PC1. SW2 reçoit cette trame sur
       le port 2 et met à jour l'entrée de PC2 (UPDATED, port 2). La trame
       "received" de PC1 arrive alors à PC2 (FORWARD vers SW2.2).

    Les façons dont la situation se résorbe :
    - PC2 émet une trame (n'importe laquelle, broadcast compris) : le switch
      met à jour son entrée. C'est ce que montre le scénario.
    - Expiration : sans trafic de PC2, l'entrée disparaît après 20 s. PC2
      redevient inconnu, la trame suivante est inondée et atteint PC2.
    - Câble débranché : un vrai switch efface les entrées d'un port quand
      on débranche son câble. PC2 redevient inconnu, la trame est inondée
      et atteint PC2. Ce simulateur ne le fait pas, c'est pour ça que la
      trame "lost" est perdue ici.

    """
    sw1 = Switch("SW1", num_ports=4)
    sw2 = Switch("SW2", num_ports=4)
    pc1 = Host("PC1", Address.next())
    pc2 = Host("PC2", Address.next())
    pc1.ports[0].connect(sw1.ports[0])
    pc2.ports[0].connect(sw2.ports[0])
    sw1.ports[1].connect(sw2.ports[1])
    pc1.send(pc2.get_address())
    pc2.send(pc1.get_address())
    sw1.table.dump()
    sw2.table.dump()
    pc2.ports[0].disconnect()
    pc2.ports[0].connect(sw2.ports[2])
    Global.advance_time(1)
    pc1.send(pc2.get_address(), "lost")
    Global.advance_time(1)
    pc2.send(pc1.get_address(), "im here")
    pc1.send(pc2.get_address(), "received")
    sw1.table.dump(); sw2.table.dump()
@register_scenario("mac-spoofing")
def mac_spoofing():
    """
    Topologie : un switch SW1 avec 3 hôtes.
        VICTIM -- SW1.0 | PC -- SW1.1 | ATTACKER -- SW1.2

    1) Situation normale : VICTIM envoie "hello" à PC, puis PC répond
       "pour victim 1". SW1 associe VICTIM au port 0 et PC au port 1.
       La réponse est transmise (FORWARD) vers le port 0 et VICTIM la reçoit.

    2) Attaque : ATTACKER envoie une trame "spoof" dont l'adresse source
       est celle de VICTIM (pc.send(..., src=...)). SW1 apprend toujours
       l'adresse source sans vérifier qui l'envoie : il met donc à jour
       l'entrée de VICTIM vers le port 2 (log "UPDATED, 00-00-00-00-00-01
       on port index 2").

    3) Résultat : PC envoie "pour victim 2". SW1 consulte sa table et fait
       FORWARD vers le port 2. C'est ATTACKER qui reçoit la trame, et VICTIM
       ne la reçoit pas. Le mode promiscuous est nécessaire : sans lui, le
       port d'ATTACKER rejetterait la trame, puisqu'elle ne lui est pas
       adressée.

    Limite de l'attaque : dès que VICTIM émet une trame, SW1 remet son
    entrée sur le port 0. L'attaquant doit donc renvoyer régulièrement des
    trames usurpées pour garder le trafic détourné.
    """
    sw1 = Switch("SW1", num_ports=3)
    victim = Host("VICTIM", Address.next())
    pc = Host("PC", Address.next())
    attacker = Host("ATTACKER", Address.next())
    victim.ports[0].connect(sw1.ports[0])
    pc.ports[0].connect(sw1.ports[1])
    attacker.ports[0].connect(sw1.ports[2])
    attacker.ports[0].enable_promiscuous()
    victim.send(pc.get_address(), "hello")
    pc.send(victim.get_address(), "pour victim 1")
    sw1.table.dump()
    Global.advance_time(1)
    attacker.send(pc.get_address(), "spoof", src=victim.get_address())
    pc.send(victim.get_address(), "pour victim 2")
    sw1.table.dump()

@register_scenario("broadcast-storm")
def broadcast_storm():
    """
    Topologie redondante (boucle) : triangle de 3 switches.
        PC1 -- SW1.0   PC2 -- SW2.0
        SW1.1 -- SW2.1 | SW2.2 -- SW3.1 | SW3.2 -- SW1.2

    1) Broadcast de PC1 : chaque switch inonde la trame sur tous ses ports
       sauf le port d'entrée, donc aussi sur ses deux liens vers les autres
       switches. La trame revient à SW1 par l'autre côté du triangle, est
       de nouveau inondée, et ainsi de suite. Rien ne l'arrête : Ethernet
       n'a pas de champ de durée de vie (contrairement au TTL d'IP), et un
       broadcast est toujours inondé. Dans les logs : BROADCAST répété sur
       les 3 switches, PC2 reçoit la même trame 10 fois, et PC1 reçoit
       9 fois son propre broadcast. Le simulateur s'arrête avec l'exception
       "Frame looping back to switch SW1 (exceeded 10 passages)". Sans ce
       garde-fou, la boucle serait infinie et saturerait les liens.

       Effet secondaire : les tables sont corrompues. À chaque passage, les
       switches réapprennent PC1 sur le port d'où revient la trame (UPDATED
       en boucle). À la fin, SW1 associe PC1 au port 2 alors que PC1 est
       branché sur le port 0.

    2) Unicast PC1 -> PC2 : le même problème se produit. PC2 n'a jamais émis
       de trame, il est donc inconnu de tous les switches. Une destination
       inconnue est inondée exactement comme un broadcast (FLOOD), et la
       trame tourne aussi en boucle (PC2 la reçoit 9 fois, puis exception).

       Un unicast vers une destination connue de façon cohérente par tous
       les switches ne bouclerait pas : il serait transmis (FORWARD) sur un
       seul chemin. Mais dans cette topologie, les tables ne se remplissent
       que par des inondations, qui bouclent et corrompent les tables. Le
       problème touche donc aussi l'unicast en pratique.

    """
    sw1 = Switch("SW1", num_ports=3)
    sw2 = Switch("SW2", num_ports=3)
    sw3 = Switch("SW3", num_ports=3)
    pc1 = Host("PC1", Address.next())
    pc2 = Host("PC2", Address.next())
    pc1.ports[0].connect(sw1.ports[0])
    pc2.ports[0].connect(sw2.ports[0])
    sw1.ports[1].connect(sw2.ports[1])
    sw2.ports[2].connect(sw3.ports[1])
    sw3.ports[2].connect(sw1.ports[2])

    try:
        pc1.send(Address.BROADCAST, "broadcast")
    except Exception as e:
        print("EXCEPTION:", e)
    sw1.table.dump(); sw2.table.dump(); sw3.table.dump()

    Global.advance_time(1)
    try:
        pc1.send(pc2.get_address(), "unicast")
    except Exception as e:
        print("EXCEPTION:", e)

def main():
    if len(sys.argv) != 2:
        sys.stderr.write("Error: invalid number of arguments\n")
        print("\nUsage: python3 main.py list | <scenario>")
        sys.exit(-1)
        
    scenario_name = sys.argv[1]
    if scenario_name == "list":
        print("Available scenarios:", ", ".join(sorted(SCENARIOS.keys())))
    elif scenario_name not in SCENARIOS:
        sys.stderr.write(f"Error: unknown scenario \"{scenario_name}\"\n")
        sys.exit(-1)
    else:
        SCENARIOS[scenario_name]()

    sys.exit(0)


if __name__ == '__main__':
    main()
