# Compiler et installer PhotoSync (iPhone normal)

PhotoSync est une petite app SwiftUI qui envoie toute la photothèque vers ton PC.
Sur un iPhone **non jailbreaké** c'est la seule voie « app installée » : l'app
demande la permission Photos, la personne tape **Autoriser l'accès à toutes les
photos**, et l'app envoie. Il n'y a pas d'installation silencieuse possible.

## 1. Préparer le PC (récepteur)

```
cd iphone-app
python receiver.py --port 8080 --token MONTOKEN --outdir received
```

Note l'IP du PC :

```
ipconfig        # cherche "Adresse IPv4" (ex: 192.168.1.10)
```

Le PC et l'iPhone doivent être sur le **même Wi-Fi**.

## 2. Configurer l'app

Ouvre `PhotoSync/Config.swift` et mets :

```swift
static let serverURL = "http://192.168.1.10:8080"   // IP du PC + port
static let token     = "MONTOKEN"                    // le même que receiver.py
```

## 3. Compiler (Mac + Xcode obligatoire)

1. Xcode → **File > New > Project > iOS App**.
2. Nom : `PhotoSync`, Interface : **SwiftUI**, Language : **Swift**.
3. Supprime le `ContentView.swift` et le `<Nom>App.swift` générés.
4. Glisse les 4 fichiers de `PhotoSync/` dans le projet :
   `PhotoSyncApp.swift`, `ContentView.swift`, `Uploader.swift`, `Config.swift`.
5. Onglet **Info** de la cible → ajoute :
   - `NSPhotoLibraryUsageDescription` = « PhotoSync doit accéder à la photothèque. »
   - (Already in Info.plist fourni) `NSAppTransportSecurity > NSAllowsArbitraryLoads = true`
6. Onglet **Signing & Capabilities** → choisis ton équipe (Team).
7. Branche l'iPhone en USB, sélectionne-le comme cible, **Run**. Ça installe l'app.

## 4. Installer sans câble / sur un autre iPhone

Le fichier compilé doit être **signé**. Options réelles :

| Méthode | Durée de signature | Pré-requis |
|---|---|---|
| **AltStore** (compte Apple gratuit) | 7 jours, à re-signer | AltServer sur le PC + même Wi-Fi |
| **TestFlight** | 90 jours | compte App Store Connect (payant) |
| **Certificat entreprise** | 1 an | certificat enterprise valide |
| **TrollStore** | permanent | iPhone compatible (bug CoreTrust), pas besoin de signature |

### AltStore (le plus simple, gratuit)
1. Installe **AltServer** sur le PC (altstore.io).
2. Branche l'iPhone, AltServer → *Install AltStore* → choisis ton Apple ID.
3. Sur l'iPhone : l'app **AltStore** apparaît. Va dans *My Apps* → **+** →
   sélectionne le `.ipa` de PhotoSync.
4. À la première ouverture : *Réglages > Général > VPN et gestion de
   l'appareil* → fais confiance à ton certificat développeur.
5. Re-signe tous les 7 jours via AltStore (même Wi-Fi).

### TrollStore (si l'iPhone est compatible)
1. Installe **TrollStore** sur l'iPhone.
2. Exporte PhotoSync en `.ipa` (Xcode → Product > Archive → Distribute >
   *Development* / ou `xcodebuild -exportArchive`).
3. Ouvre le `.ipa` avec TrollStore → *Install*. Permanent, pas de re-signature.

## 5. Ce que la personne doit faire sur l'iPhone

1. Ouvrir **PhotoSync**.
2. Taper **Démarrer l'envoi**.
3. Au popup : **Autoriser l'accès à toutes les photos** (pas « Sélection limitée »).
4. **Laisser l'app ouverte** jusqu'à la fin. iOS suspend une app en arrière-plan :
   si elle est fermée, elle reprendra à la prochaine ouverture (les photos déjà
   envoyées ne sont pas renvoyées).

## 6. Récupérer les photos

Sur le PC, les fichiers arrivent dans `iphone-app/received/`, avec la bonne
extension (`.jpg`, `.heic`, `.mp4`, `.mov` …) détectée automatiquement.

## Limites honnêtes

- Ça marche seulement si la permission **toutes les photos** est accordée.
- Pas de fonctionnement garanti écran verrouillé : garde l'app au premier plan.
- Aucune lecture des messages, mots de passe ou données d'autres apps — l'app
  est dans son bac à sable. Pour ça, il faut la voie jailbreak.
