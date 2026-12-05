from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/projectx/demo"
def edit(path, pairs):
    s = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in s:
            raise RuntimeError("Trecho nao encontrado: " + str(path) + ": " + old[:80])
        s = s.replace(old, new)
    path.write_text(s, encoding="utf-8")

edit(java / "LocalPairing.java", [
    ("String portText, String code, Done done", "String code, Done done"),
    ('''        int port;
        try { port = Integer.parseInt(portText); } catch (Exception e) { port = 0; }
        if (port < 1 || port > 65535 || code == null || !code.matches("[0-9]{6}")) {
            update("error", "Informe a porta de pareamento e o código de 6 dígitos."); return false;
        }
        final int selectedPort = port;''', '''        if (code == null || !code.matches("[0-9]{6}")) {
            update("error", "Informe o código de 6 dígitos."); return false;
        }'''),
    ('update("busy", "Pareando com o próprio aparelho…");', 'update("busy", "Localizando pareamento no próprio aparelho…");'),
    ('                KeyStore ks =', '''                android.net.nsd.NsdServiceInfo endpoint = LocalDiscovery.find(context.getApplicationContext());
                if (endpoint == null) {
                    update("error", "Não encontrei o pareamento local. Mantenha a caixa de código aberta e tente novamente.");
                    return;
                }
                update("busy", "Pareando com o próprio aparelho…");
                KeyStore ks ='''),
    ('client.pair("127.0.0.1", selectedPort, code)', 'client.pair(endpoint.getHost().getHostAddress(), endpoint.getPort(), code)'),
    ('Confira a porta, o código e a depuração sem fio.', 'Confira o código e a depuração sem fio.')
])
edit(java / "MainActivity.java", [
    ("public void pair(String port, String code) { LocalPairing.submit(MainActivity.this, port, code, null); }",
     "public void pair(String code) { LocalPairing.submit(MainActivity.this, code, null); }")
])
edit(java / "PairingReplyReceiver.java", [
    ('''String[] parts = value == null ? new String[0] : value.toString().trim().split("\\\\s+");
        if (parts.length != 2 || !parts[0].matches("[0-9]{1,5}") || !parts[1].matches("[0-9]{6}")) {''',
     '''String code = value == null ? "" : value.toString().trim();
        if (!code.matches("[0-9]{6}")) {'''),
    ("Formato inválido. Reabra a notificação e informe porta e código.", "Formato inválido. Reabra a notificação e informe os seis dígitos."),
    ("LocalPairing.submit(app, parts[0], parts[1],", "LocalPairing.submit(app, code,")
])
edit(java / "PairingNotifications.java", [
    ("Porta código (ex.: 12345 012345)", "Código de 6 dígitos"),
    ("Inserir porta e código", "Inserir código"),
    ("responda com porta e código.", "responda com o código de seis dígitos."),
    ("Digite a porta e o código separados por espaço.", "Digite apenas o código de seis dígitos.")
])
(java / "LocalDiscovery.java").write_text('''package com.projectx.demo;

import android.content.Context;
import android.net.nsd.NsdManager;
import android.net.nsd.NsdServiceInfo;
import java.net.NetworkInterface;
import java.net.InetAddress;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/** Discover only the pairing service advertised by this device. */
final class LocalDiscovery {
    private static final String TYPE = "_adb-tls-pairing._tcp.";
    static NsdServiceInfo find(Context context) throws Exception {
        NsdManager nsd = context.getSystemService(NsdManager.class);
        if (nsd == null) return null;
        LinkedBlockingQueue<NsdServiceInfo> services = new LinkedBlockingQueue<>();
        NsdManager.DiscoveryListener listener = new NsdManager.DiscoveryListener() {
            public void onDiscoveryStarted(String type) {}
            public void onDiscoveryStopped(String type) {}
            public void onStartDiscoveryFailed(String type, int error) {}
            public void onStopDiscoveryFailed(String type, int error) {}
            public void onServiceLost(NsdServiceInfo service) {}
            public void onServiceFound(NsdServiceInfo service) { services.offer(service); }
        };
        nsd.discoverServices(TYPE, NsdManager.PROTOCOL_DNS_SD, listener);
        long deadline = android.os.SystemClock.elapsedRealtime() + 5000;
        try {
            while (android.os.SystemClock.elapsedRealtime() < deadline) {
                long left = deadline - android.os.SystemClock.elapsedRealtime();
                NsdServiceInfo service = services.poll(Math.max(1, left), TimeUnit.MILLISECONDS);
                if (service == null) break;
                CountDownLatch resolved = new CountDownLatch(1);
                AtomicReference<NsdServiceInfo> result = new AtomicReference<>();
                try {
                    nsd.resolveService(service, new NsdManager.ResolveListener() {
                        public void onResolveFailed(NsdServiceInfo info, int error) { resolved.countDown(); }
                        public void onServiceResolved(NsdServiceInfo info) { result.set(info); resolved.countDown(); }
                    });
                } catch (RuntimeException e) { continue; }
                if (!resolved.await(Math.max(1, deadline - android.os.SystemClock.elapsedRealtime()), TimeUnit.MILLISECONDS)) break;
                NsdServiceInfo info = result.get();
                if (info == null || info.getPort() < 1 || info.getPort() > 65535) continue;
                InetAddress host = info.getHost();
                if (host != null && !host.isAnyLocalAddress() && !host.isMulticastAddress()
                        && (host.isLoopbackAddress() || NetworkInterface.getByInetAddress(host) != null)) return info;
            }
            return null;
        } finally {
            try { nsd.stopServiceDiscovery(listener); } catch (RuntimeException ignored) {}
        }
    }
}
''', encoding="utf-8")
edit(root / "app/src/main/assets/index.html", [
    ("grid-template-columns: .8fr 1.2fr", "grid-template-columns: 1fr"),
    ("    #port{letter-spacing:0;font-size:14px}", ""),
    ("Informe a porta temporária e o código de 6 dígitos", "Digite o código de 6 dígitos"),
    ("com a porta e o código.", "com o código de seis dígitos."),
    ('<input class="digits" id="port" type="text" inputmode="numeric" autocomplete="off" aria-label="Porta temporária de pareamento" placeholder="Porta" maxlength="5">', ""),
    ("[$('digits'),$('port')].includes(document.activeElement)", "$('digits')===document.activeElement"),
    ("['digits','port']", "['digits']"),
    (r"    $('port').oninput = () => { $('port').value = $('port').value.replace(/\D/g,'').slice(0,5); };", ""),
    ("const port = $('port').value, code = $('digits').value;", "const code = $('digits').value;"),
    (r"if(!/^\d{6}$/.test(code) || !/^\d{1,5}$/.test(port) || +port<1 || +port>65535){ toast('Informe a porta válida e o código de seis dígitos.'); return; }", r"if(!/^\d{6}$/.test(code)){ toast('Informe o código de seis dígitos.'); return; }"),
    ("b.pair(port,code)", "b.pair(code)")
])
print("Interface e pareamento local atualizados: somente codigo.")


# Diagnostic output: show the failing stage and exception class, never the
# pairing code, keys, addresses or raw exception text.
edit(java / "LocalPairing.java", [
    ("WORKER.execute(() -> {\n            try {", "WORKER.execute(() -> {\n            String stage = \"Descoberta local\";\n            try {"),
    ('                KeyStore ks =', '                stage = "Android Keystore";\n                KeyStore ks ='),
    ('                AbsAdbConnectionManager client =', '                stage = "Inicializacao da biblioteca";\n                AbsAdbConnectionManager client ='),
    ('                boolean ok = client.pair(', '                stage = "Pareamento TLS";\n                boolean ok = client.pair('),
    ('                update("error", "Não foi possível parear. Confira o código e a depuração sem fio.");',
     '                Throwable cause = e;\n                for (int depth = 0; depth < 4 && cause.getCause() != null && cause.getCause() != cause; depth++) cause = cause.getCause();\n                update("error", stage + ": " + e.getClass().getSimpleName() + (cause == e ? "" : " / " + cause.getClass().getSimpleName()) + ".");')
])
edit(root / "app/build.gradle", [
    ("versionCode 2; versionName '2.0-wifi'", "versionCode 3; versionName '2.1-diagnostico'")
])
print("Diagnostico de pareamento habilitado.")


# Conscrypt TLS client-signing compatibility (google/conscrypt#718).
# Use a new dedicated AndroidKeyStore alias to avoid reusing the previous
# key's immutable authorization parameters. No trust or protocol changes.
edit(java / "LocalPairing.java", [
    ('"external_remote_local_pairing"', '"external_remote_local_pairing_tls_v2"'),
    ('.setSignaturePaddings(KeyProperties.SIGNATURE_PADDING_RSA_PKCS1, KeyProperties.SIGNATURE_PADDING_RSA_PSS)',
     '.setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)\n                        .setSignaturePaddings(KeyProperties.SIGNATURE_PADDING_RSA_PKCS1, KeyProperties.SIGNATURE_PADDING_RSA_PSS)')
])
edit(root / "app/build.gradle", [
    ("versionCode 3; versionName '2.1-diagnostico'", "versionCode 4; versionName '2.2-tls'")
])
print("Compatibilidade da chave TLS atualizada.")
