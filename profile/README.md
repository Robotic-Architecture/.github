> [!NOTE]
> Accès au [.github](https://github.com/Robotic-Architecture/.github/tree/main)

## Ateliers
> [!IMPORTANT]
> Les **captures d'écrans et photos** des ateliers doivent être compilées dans un document **.pdf** à nous envoyer (Gabriel BETTON, Titouan BELIER) d'ici le **18 Décembre**.

## Introduction
> [!IMPORTANT]
> Remplissez le tableur avec la composition de vos équipes :
> https://docs.google.com/spreadsheets/d/114GwJVYrzvWO5Jqym2C0UedIeZ8R9dw4E8vfuHBlq-Q/edit?usp=sharing

## Défis

Les **défis** seront réguliers et constitueront la base de votre **évaluation**.

Lorsqu'un défi est prévu pour le jour, vous aurez **la séance pour nous en faire la démonstration** (pas tous sur la dernière demi-heure).

Selon le défi quelques **slides d'explication** seront appréciées.

> [!IMPORTANT]
> Il y a **6 défis** et **6 membres** par équipe, chaque membre devra présenter un défi.

| N°  | Défi  | Date |
|------|------|-----|
| 1 | Prise en main | 30/11  |
| 2 | Trajectoire autonome boucle ouverte   | 14/12  |
| 3 | Trajectoire autonome boucle fermée | 13/01  |
| 4 | Tir sur cibles en statique | 20/01  |
| 5 | Parcours Laser Run | 10/02  |
| 6 | Duel | 24/02  |

Le planning des futures séances et défis :
![](planning.png)

Le prévisionnel de la répartition des tâches :
![](previsionnel.png)

### 1. Prise en main
L'objectif est de se familiariser avec le fonctionnement du robot, prendre connaissance de la documentation, configurer la Rapsberry et les environnements de travail.

> [!TIP]
> - Démarrage du robot
> - Connection au robot (cf [documentation](https://www.waveshare.com/wavego-pro.htm?sku=32193) et [github](https://github.com/waveshareteam/WAVEGO_Pro/tree/main))
> - Configuration du réseau pour le différencier (cf [fichier de configuration](https://github.com/waveshareteam/WAVEGO_Pro/blob/main/ugv_rpi/AccessPopup/accesspopup))
> - Configuration de l'environnement de travail (Jupyter ou ROS2 à réfléchir)

> [!IMPORTANT]  
> ⭐ Faire marcher le robot le long d'une boucle prédéfinie, en contrôle manuel. 
>
> ![](wavego_defi1.png)

### 2. Trajectoire autonome boucle ouverte
L'objectif est de faire parcourir au robot une trajectoire prédéfinie en boucle ouverte, en autonome sans contrôle manuel

> [!TIP]
> - Comprendre la méthode de communication entre la Raspberry et l'ESP32
> - Programmer une séquence de mouvement pour parcourir approximativement la trajectoire désirée.

> [!IMPORTANT]  
> ⭐ Faire marcher le robot le long d'une boucle prédéfinie, en autonome. Préciser l'approche utilisée. 
>
> ![](wavego_defi2.png)

### 3. Trajectoire autonome boucle fermée
L'objectif est de faire parcourir au robot une trajectoire prédéfinie en boucle fermée, en autonome sans contrôle manuel à l'aide des codes Aruco.

![](wavego_aruco.png)

> [!TIP]
> - Utiliser la caméra avant pour identifier des codes Aruco
> - Connaissant leur position dans le monde et leur position sur la caméra, calculer la position du robot
> - Coder un algorithme pour suivre la trajectoire définir dans le repère monde

> [!IMPORTANT]  
> ⭐ Faire marcher le robot le long d'une boucle prédéfinie, en autonome. Préciser la méthode utilisée pour le positionnement et le contrôle de la trajectoire. 
>
> ![](wavego_defi3.png)

### 4. Tir sur cible en statique
L'objectif est de "tirer" sur des cibles Aruco avec un émetteur IR.

![](ir_rpi_cannon.png)

> [!TIP]
> - Un guide d'utilisation de la LED IR est disponible dans educational ressources [ici](https://github.com/Robotic-Architecture/.github/tree/main/educationnal_ressources/2026/shoot_IR).
> - Utiliser les servos la carte de commande et la caméra fournis
> - Concevoir et fabriquer une tourelle Pan & Tilt pour orienter un émetteur IR
> - Utiliser la caméra sur la tourelle pour viser les cibles Aruco
> - S'asssurer d'avoir atteint la cible en attendant un retour UDP/TCP ou ROS2

> [!IMPORTANT]
> **Le cylindre "canon" doit mesurer 50mm de long et 15mm de diamètre**
> ⭐ Tirer sur 3 cibles Aruco en s'assurant de les avoir bien touchées. Préciser la méthode utilisée et les choix de conception de la tourelle.
>
> ![](wavego_defi4.png)

### 5. Parcours Laser Run
L'objectif est de combiner les défis 3 et 4 pour tirer sur des cibles Aruco tout en parcourant une trajectoire prédéfinie en boucle fermée

> [!TIP]
> - Bien combiner les différents codes pour que tout fonctionne en même temps

> [!IMPORTANT]  
> ⭐ Faire marcher le robot le long d'une boucle prédéfinie, en autonome et tirer sur des cibles Aruco.
>
> ![](wavego_defi5.png)

### 6. Duel
L'objectif est de faire affronter en duel deux robots.

> [!TIP]
> - Equiper le robot d'un récepteur IR pour détecter les tirs
> - Décider de la stratégie de jeu pour affronter l'autre robot

> [!IMPORTANT]  
> ⭐ Faire un duel entre deux robots, les termes du jeu seront à définir.
>
> ![](wavego_defi6.png)



## Link to student repositories

- [Brazilian Team]()
