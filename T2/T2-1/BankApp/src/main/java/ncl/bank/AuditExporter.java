package ncl.bank;

import java.io.IOException;

public class AuditExporter {
	public void export(String filename) throws IOException {
		String command = "export-log " + filename;
		Runtime.getRuntime().exec(command);
	}
}
