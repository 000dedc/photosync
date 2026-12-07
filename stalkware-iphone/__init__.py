"""iOS tooling for stalkware: jailbroken SSH toolkit + iCloud photo puller.

iOS does not permit a general background surveillance agent on stock devices.
What actually works splits by device state — see `README.md` in this package.
This module ships the two practical operator paths:

  ssh_toolkit  — full access over SSH to a *jailbroken* iPhone (photos, apps,
                 app sandboxes, keychain via a root dumper, arbitrary files),
                 plus reverse-SSH-tunnel persistence.
  icloud_pull  — iCloud Photo Library extraction for a *non-jailbroken* device,
                 given the Apple ID, password, and 2FA.
"""
