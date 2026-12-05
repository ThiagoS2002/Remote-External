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


# Explicit, temporary connection diagnostic. No shell or service streams.
edit(java / "LocalDiscovery.java", [
    ("static NsdServiceInfo find(Context context) throws Exception {",
     '''static NsdServiceInfo find(Context context) throws Exception {
        return find(context, TYPE);
    }
    static NsdServiceInfo find(Context context, String type) throws Exception {'''),
    ("nsd.discoverServices(TYPE, NsdManager.PROTOCOL_DNS_SD, listener);",
     "nsd.discoverServices(type, NsdManager.PROTOCOL_DNS_SD, listener);")
])
edit(java / "LocalPairing.java", [
    ("    private static void update(String s, String m)", '''    static synchronized void testConnection(Context context) {
        if (busy) return;
        if (Build.VERSION.SDK_INT < 30) { update("error", "Requer Android 11 ou superior."); return; }
        busy = true;
        update("busy", "Testando conexão ADB local…");
        WORKER.execute(() -> {
            AbsAdbConnectionManager client = null;
            boolean verified = false;
            String result = "Teste ADB não concluído.";
            try {
                KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
                ks.load(null);
                final PrivateKey key = (PrivateKey) ks.getKey(ALIAS, null);
                final Certificate cert = ks.getCertificate(ALIAS);
                if (key == null || cert == null) {
                    result = "Realize o pareamento primeiro.";
                    return;
                }
                android.net.nsd.NsdServiceInfo service = LocalDiscovery.find(context.getApplicationContext(), "_adb-tls-connect._tcp.");
                if (service == null) {
                    result = "Serviço ADB local não encontrado. Confira a depuração sem fio.";
                    return;
                }
                client = new AbsAdbConnectionManager() {
                    @Override protected PrivateKey getPrivateKey() { return key; }
                    @Override protected Certificate getCertificate() { return cert; }
                    @Override protected String getDeviceName() { return "External Remote Local"; }
                };
                client.setApi(Build.VERSION.SDK_INT);
                client.setTimeout(8, java.util.concurrent.TimeUnit.SECONDS);
                client.setThrowOnUnauthorised(true);
                verified = client.connect(service.getHost().getHostAddress(), service.getPort()) && client.isConnected();
                result = verified ? "ADB verificado. Teste encerrado." : "Conexão ADB não confirmada.";
            } catch (Exception | LinkageError e) {
                result = "Teste ADB: " + e.getClass().getSimpleName();
            } finally {
                if (client != null) {
                    try { client.disconnect(); } catch (Exception e) {
                        verified = false;
                        result = "Falha ao encerrar teste ADB.";
                    }
                }
                update(verified ? "paired" : "error", result);
                synchronized (LocalPairing.class) { busy = false; }
            }
        });
    }
    private static void update(String s, String m)''')
])
edit(java / "MainActivity.java", [
    ("  @JavascriptInterface public String status() {",
     '''  @JavascriptInterface public void testAdb() { LocalPairing.testConnection(MainActivity.this); }
  @JavascriptInterface public String status() {''')
])
edit(root / "app/src/main/assets/index.html", [
    ('<button id="connect" class="primary connect"><span>PAREAR</span></button>',
     '''<div style="display:flex;gap:6px">
          <button id="connect" class="primary connect" style="flex:1;min-width:0"><span>PAREAR</span></button>
          <button id="test-adb" class="primary connect" style="flex:1;min-width:0"><span>TESTAR ADB</span></button>
        </div>'''),
    ("    $('connect').onclick = () => {",
     "    $('test-adb').onclick = () => native(b => { b.testAdb(); refreshPairing(); });\n    $('connect').onclick = () => {"),
    ("$('connect').disabled=status.state==='busy';",
     "$('connect').disabled=status.state==='busy'; $('test-adb').disabled=status.state==='busy';")
])
edit(root / "app/build.gradle", [
    ("versionCode 4; versionName '2.2-tls'", "versionCode 5; versionName '2.3-diagnostico-adb'")
])
print("Teste temporario ADB habilitado.")


# Automatically start a bounded local connectivity diagnostic after pairing.
# No commands, stream access, reconnect loop or system-setting changes.
edit(java / "LocalPairing.java", [
    ('    private static volatile String state = "idle";',
     '    private static volatile long adbDeadline = 0L;\n    private static volatile String state = "idle";'),
    ('static String message() { return message; }', '''static String message() {
        if ("active".equals(state)) {
            long seconds = Math.max(0L, (adbDeadline - android.os.SystemClock.elapsedRealtime() + 999L) / 1000L);
            return String.format(java.util.Locale.ROOT, "ADB ativo • %02d:%02d", seconds / 60L, seconds % 60L);
        }
        return message;
    }'''),
    ('Pareamento confirmado (sem sessão ADB ativa).', 'Pareamento confirmado. Iniciando teste ADB local…'),
    ('''                synchronized (LocalPairing.class) { busy = false; }
                if (done != null) done.finished();''',
     '''                synchronized (LocalPairing.class) {
                    boolean startTest = "paired".equals(state);
                    busy = false;
                    try { if (done != null) done.finished(); }
                    finally { if (startTest) testConnection(context.getApplicationContext()); }
                }'''),
    ('                result = verified ? "ADB verificado. Teste encerrado." : "Conexão ADB não confirmada.";', '''                if (verified) {
                    adbDeadline = android.os.SystemClock.elapsedRealtime() + 180000L;
                    update("active", "ADB ativo");
                    try { PairingNotifications.result(context, "ADB ativo por até 3 minutos."); } catch (RuntimeException ignored) {}
                    while (android.os.SystemClock.elapsedRealtime() < adbDeadline && client.isConnected()) {
                        Thread.sleep(Math.min(500L, Math.max(1L, adbDeadline - android.os.SystemClock.elapsedRealtime())));
                    }
                    result = android.os.SystemClock.elapsedRealtime() >= adbDeadline
                        ? "Tempo encerrado. Sessão ADB fechada."
                        : "Conexão ADB encerrada antes do limite.";
                } else {
                    result = "Conexão ADB não confirmada.";
                }'''),
    ('''                update(verified ? "paired" : "error", result);
                synchronized (LocalPairing.class) { busy = false; }''',
     '''                adbDeadline = 0L;
                update(verified ? "paired" : "error", result);
                try { PairingNotifications.result(context, result); } catch (RuntimeException ignored) {}
                synchronized (LocalPairing.class) { busy = false; }''')
])
edit(java / "MainActivity.java", [
    ('  @JavascriptInterface public void testAdb() { LocalPairing.testConnection(MainActivity.this); }\n', '')
])
edit(root / "app/src/main/assets/index.html", [
    ('''<div style="display:flex;gap:6px">
          <button id="connect" class="primary connect" style="flex:1;min-width:0"><span>PAREAR</span></button>
          <button id="test-adb" class="primary connect" style="flex:1;min-width:0"><span>TESTAR ADB</span></button>
        </div>''', '<button id="connect" class="primary connect"><span>CONECTAR</span></button>'),
    ("    $('test-adb').onclick = () => native(b => { b.testAdb(); refreshPairing(); });\n", ""),
    ("$('connect').disabled=status.state==='busy'; $('test-adb').disabled=status.state==='busy';",
     "$('connect').disabled=status.state==='busy'||status.state==='active';"),
    ('#pair-status[data-state="paired"]{', '#pair-status[data-state="active"],#pair-status[data-state="paired"]{')
])
edit(root / "app/build.gradle", [
    ("versionCode 5; versionName '2.3-diagnostico-adb'", "versionCode 6; versionName '2.4-adb-3min'")
])
print("Diagnostico automatico de 3 minutos habilitado.")


# Distinguish pairing from connection failure, and report the failing stage.
# No raw exception messages, credentials, commands or endpoints are displayed.
edit(java / "LocalPairing.java", [
    ('            String result = "Teste ADB não concluído.";',
     '            String result = "Teste ADB não concluído.";\n            String stage = "Chave local";'),
    ('                android.net.nsd.NsdServiceInfo service = LocalDiscovery.find(context.getApplicationContext(), "_adb-tls-connect._tcp.");',
     '                stage = "Descoberta do serviço";\n                android.net.nsd.NsdServiceInfo service = LocalDiscovery.find(context.getApplicationContext(), "_adb-tls-connect._tcp.");'),
    ('                client.setApi(Build.VERSION.SDK_INT);',
     '                client.setApi(Build.VERSION.SDK_INT);'),
    ('                verified = client.connect(service.getHost().getHostAddress(), service.getPort()) && client.isConnected();',
     '                stage = "Conexão ADB";\n                verified = client.connect(service.getHost().getHostAddress(), service.getPort()) && client.isConnected();\n                stage = "Monitoramento da sessão";'),
    ('                result = "Teste ADB: " + e.getClass().getSimpleName();',
     '''                verified = false;
                Throwable cause = e;
                String detail = e.getClass().getSimpleName();
                String category = "";
                for (int depth = 0; depth < 5 && cause != null; depth++) {
                    String msg = String.valueOf(cause.getMessage()).toLowerCase(java.util.Locale.ROOT);
                    if (cause instanceof java.net.SocketTimeoutException || msg.contains("timed out") || msg.contains("timeout")) category = "Tempo limite";
                    else if (msg.contains("refused")) category = "Conexão recusada";
                    else if (msg.contains("reset") || msg.contains("broken pipe")) category = "Conexão interrompida";
                    else if (msg.contains("unauthor") || msg.contains("authentication failed")) category = "Autorização recusada";
                    else if (msg.contains("closed") || msg.contains("end of stream") || cause instanceof java.io.EOFException) category = "Conexão fechada";
                    else if (cause instanceof javax.net.ssl.SSLException) category = "Falha TLS";
                    Throwable next = cause.getCause();
                    if (next == null || next == cause) break;
                    cause = next;
                    detail += " / " + cause.getClass().getSimpleName();
                }
                result = stage + ": " + detail + (category.isEmpty() ? "" : " • " + category);''')
])
edit(root / "app/build.gradle", [
    ("versionCode 6; versionName '2.4-adb-3min'", "versionCode 7; versionName '2.5-diagnostico-conexao'")
])
print("Diagnostico de conexao detalhado habilitado.")


# A refused socket can be caused by a stale mDNS announcement. Retry once
# after fresh local discovery; never retry authorization/TLS failures.
edit(java / "LocalPairing.java", [
    ('''                stage = "Conexão ADB";
                verified = client.connect(service.getHost().getHostAddress(), service.getPort()) && client.isConnected();
                stage = "Monitoramento da sessão";''',
     '''                stage = "Conexão ADB";
                try {
                    verified = client.connect(service.getHost().getHostAddress(), service.getPort()) && client.isConnected();
                } catch (java.io.IOException first) {
                    boolean refused = false;
                    Throwable cause = first;
                    for (int depth = 0; depth < 5 && cause != null; depth++) {
                        if (String.valueOf(cause.getMessage()).toLowerCase(java.util.Locale.ROOT).contains("refused")) refused = true;
                        Throwable next = cause.getCause();
                        if (next == cause) break;
                        cause = next;
                    }
                    if (!refused) throw first;
                    try { client.disconnect(); } catch (Exception ignored) {}
                    Thread.sleep(1500L);
                    stage = "Redescoberta local";
                    service = LocalDiscovery.find(context.getApplicationContext(), "_adb-tls-connect._tcp.");
                    if (service == null) {
                        result = "Serviço ADB local indisponível após pareamento.";
                        return;
                    }
                    client = new AbsAdbConnectionManager() {
                        @Override protected PrivateKey getPrivateKey() { return key; }
                        @Override protected Certificate getCertificate() { return cert; }
                        @Override protected String getDeviceName() { return "External Remote Local"; }
                    };
                    client.setApi(Build.VERSION.SDK_INT);
                    client.setTimeout(8, java.util.concurrent.TimeUnit.SECONDS);
                    client.setThrowOnUnauthorised(true);
                    stage = "Conexão ADB (2ª tentativa)";
                    verified = client.connect(service.getHost().getHostAddress(), service.getPort()) && client.isConnected();
                }
                stage = "Monitoramento da sessão";''')
])
edit(root / "app/build.gradle", [
    ("versionCode 7; versionName '2.5-diagnostico-conexao'", "versionCode 8; versionName '2.6-conexao-local'")
])
print("Redescoberta local limitada habilitada.")
