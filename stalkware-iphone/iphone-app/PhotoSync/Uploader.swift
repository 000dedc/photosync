import Foundation
import Photos
import UIKit

/// Thread-safe set of already-uploaded asset identifiers.
final class DoneStore {
    private let lock = NSLock()
    private var set: Set<String>

    init(_ initial: Set<String>) { self.set = initial }

    func contains(_ id: String) -> Bool {
        lock.lock(); defer { lock.unlock() }
        return set.contains(id)
    }

    func insert(_ id: String) {
        lock.lock(); set.insert(id); lock.unlock()
    }

    func snapshot() -> Set<String> {
        lock.lock(); defer { lock.unlock() }
        return set
    }
}

final class Uploader: ObservableObject {
    @Published var status = "En attente"
    @Published var uploaded = 0
    @Published var total = 0
    @Published var running = false

    private let doneKey = "photosync.done"

    func start() {
        guard !running else { return }
        running = true
        status = "Demande d'acces aux photos…"

        PHPhotoLibrary.requestAuthorization(for: .readWrite) { [weak self] auth in
            guard let self = self else { return }
            DispatchQueue.main.async {
                if auth == .authorized || auth == .limited {
                    self.run()
                } else {
                    self.status = "Acces photos refuse"
                    self.running = false
                }
            }
        }
    }

    private func run() {
        let assets = PHAsset.fetchAssets(with: nil)
        total = assets.count
        status = "Envoi en cours…"

        let done = DoneStore(Set(UserDefaults.standard.stringArray(forKey: doneKey) ?? []))
        var snapshot: [PHAsset] = []
        assets.enumerateObjects { asset, _, _ in
            if !done.contains(asset.localIdentifier) {
                snapshot.append(asset)
            }
        }

        let group = DispatchGroup()
        for asset in snapshot {
            group.enter()
            fetchData(for: asset) { [weak self] data in
                guard let self = self, let data = data else {
                    group.leave()
                    return
                }
                let filename = asset.localIdentifier
                    .replacingOccurrences(of: "/", with: "_") + ".bin"
                DispatchQueue.global(qos: .utility).async {
                    if self.upload(data: data, filename: filename) {
                        done.insert(asset.localIdentifier)
                        DispatchQueue.main.async { self.uploaded += 1 }
                    }
                    group.leave()
                }
            }
        }

        group.notify(queue: .main) { [weak self] in
            guard let self = self else { return }
            UserDefaults.standard.set(Array(done.snapshot()), forKey: self.doneKey)
            self.status = "Termine"
            self.running = false
        }
    }

    /// Returns the original bytes for photos and videos.
    private func fetchData(for asset: PHAsset, completion: @escaping (Data?) -> Void) {
        if asset.mediaType == .video {
            let resources = PHAssetResource.assetResources(for: asset)
            guard let resource = resources.first(where: { $0.type == .video }) ?? resources.first else {
                completion(nil)
                return
            }
            let options = PHAssetResourceRequestOptions()
            options.isNetworkAccessAllowed = true
            let buffer = NSMutableData()
            PHAssetResourceManager.default().requestData(for: resource, options: options) { chunk in
                buffer.append(chunk)
            } completionHandler: { error in
                completion(error == nil ? (buffer as Data) : nil)
            }
        } else {
            let options = PHImageRequestOptions()
            options.isNetworkAccessAllowed = true
            options.version = .original
            options.deliveryMode = .highQualityFormat
            PHImageManager.default().requestImageDataAndOrientation(for: asset, options: options) { data, _, _, _ in
                completion(data)
            }
        }
    }

    private func upload(data: Data, filename: String) -> Bool {
        guard let url = URL(string: Config.serverURL + "/upload") else { return false }
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue(Config.token, forHTTPHeaderField: "X-Token")
        request.setValue(filename, forHTTPHeaderField: "X-Filename")
        request.setValue("application/octet-stream", forHTTPHeaderField: "Content-Type")
        request.httpBody = data

        var success = false
        let sem = DispatchSemaphore(value: 0)
        URLSession.shared.dataTask(with: request) { _, response, _ in
            if let http = response as? HTTPURLResponse, http.statusCode == 200 {
                success = true
            }
            sem.signal()
        }.resume()
        sem.wait()
        return success
    }
}
