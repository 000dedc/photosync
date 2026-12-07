# Ce que tu envoies à la personne (iPhone normal)

C'est **une page web d'installation** (`install-page/`), pas un fichier `.ipa`
brut. Un iPhone refuse d'ouvrir un `.ipa` reçu par WhatsApp/mail : il faut un
lien `itms-services://` servi en HTTPS.

## Fichiers ici

```
install-page/
├── index.html       <- la page avec le bouton "Installer"
└── manifest.plist   <- décrit l'app + l'URL du .ipa (à modifier)
```

## Marche à suivre

1. Compile l'app et exporte le `.ipa` signé (Xcode → Archive → Distribute >
   *Enterprise* ou *Ad Hoc*).
2. Héberge en **HTTPS** (obligatoire) sur ton domaine :
   - `PhotoSync.ipa`
   - `icon.png` (512×512)
   - `manifest.plist`
   - `index.html`
3. Édite `manifest.plist` : remplace `https://TON-DOMAINE/PhotoSync.ipa` par
   l'URL réelle et `com.example.photosync` par ton bundle id.
4. Édite `index.html` : remplace `https://TON-DOMAINE/manifest.plist`.
5. Tu envoies **un seul lien** à la personne :
   `https://TON-DOMAINE/index.html`

## Ce que la personne fait

1. Ouvre le lien dans **Safari** (pas Chrome).
2. Tape **Installer PhotoSync** → **Installer**.
3. Réglages > Général > VPN et gestion de l'appareil > **faire confiance**.
4. Ouvre l'app → **Démarrer l'envoi** → **Autoriser toutes les photos**.

## Conditions pour que ça marche

- Le `.ipa` doit être **signé** par un certificat que l'iPhone acceptera :
  - **Entreprise** : ton certificat enterprise (1 an, révocable).
  - **Ad Hoc** : l'UDID de l'iPhone doit être dans le profil (100 appareils max/an).
- Sans certificat signé, l'installation échoue.
- Le lien doit être **HTTPS** (un simple `http://` local ne suffit pas pour
  `itms-services`).
