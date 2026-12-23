import java.util.List;
import proxy.Proxy;
import server.ABServer;
import server.ABServerManager;

/** Keep the GPI's local Unity WebSocket alive throughout the exam. */
public final class ExamServer {
    private static final int CONNECTION_TIMEOUT_SECONDS = 600;

    public static void main(String[] args) throws InterruptedException {
        Thread server = new Thread(() -> ABServer.main(args), "science-birds-gpi");
        server.start();
        // This single-level process starts exactly one game via the GPI.
        for (int attempt = 0; attempt < 900; attempt++) {
            List<Proxy> proxies = ABServerManager.gameProxies.peekFirst();
            if (proxies != null && !proxies.isEmpty()) {
                for (Proxy proxy : proxies) {
                    if (proxy != null) {
                        proxy.setConnectionLostTimeout(CONNECTION_TIMEOUT_SECONDS);
                    }
                }
                System.out.println("Exam GPI WebSocket timeout configured");
                return;
            }
            Thread.sleep(100);
        }
        System.err.println("Science Birds GPI proxy did not start");
        System.exit(1);
    }
}
