import com.android.apksig.ApkSigner;
import com.android.apksig.util.DataSources;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyStore;
import java.security.PrivateKey;
import java.security.cert.X509Certificate;
import java.util.List;

// Sign a freshly assembled preview in place with the local debug key.
// release.py only passes its own "*.apk.part" scratch file.
class SignApk {
    public static void main(String[] args) throws Exception {
        Path temp = Path.of(args[0]);
        if (!temp.getFileName().toString().endsWith(".apk.part") || Files.isSymbolicLink(temp)) {
            throw new IllegalArgumentException("Expected a release.py scratch file");
        }
        var file = Path.of(System.getProperty("user.home"), ".android", "debug.keystore");
        char[] password = "android".toCharArray();
        var store = KeyStore.getInstance(file.toFile(), password);
        var alias = "androiddebugkey";
        var config = new ApkSigner.SignerConfig.Builder(alias,
                (PrivateKey) store.getKey(alias, password),
                List.of((X509Certificate) store.getCertificate(alias))).build();
        var input = DataSources.asDataSource(ByteBuffer.wrap(Files.readAllBytes(temp)));
        new ApkSigner.Builder(List.of(config)).setInputApk(input).setOutputApk(temp.toFile())
                .setV4SigningEnabled(false).build().sign();
    }
}
