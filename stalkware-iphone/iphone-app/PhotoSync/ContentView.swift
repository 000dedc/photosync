import SwiftUI

struct ContentView: View {
    @StateObject private var uploader = Uploader()

    var body: some View {
        VStack(spacing: 18) {
            Text("PhotoSync")
                .font(.largeTitle.bold())

            Text(uploader.status)
                .multilineTextAlignment(.center)
                .padding(.horizontal)

            ProgressView(value: Double(uploader.uploaded),
                         total: Double(max(uploader.total, 1)))
                .padding(.horizontal)

            Text("\(uploader.uploaded) / \(uploader.total)")
                .font(.headline)

            Button(action: uploader.start) {
                Label(uploader.running ? "En cours…" : "Démarrer l'envoi",
                      systemImage: "arrow.up.circle.fill")
                    .padding()
                    .frame(maxWidth: .infinity)
            }
            .buttonStyle(.borderedProminent)
            .disabled(uploader.running)
            .padding(.horizontal)

            Spacer()

            Text("Serveur: \(Config.serverURL)")
                .font(.caption)
                .foregroundColor(.secondary)
        }
        .padding()
    }
}
