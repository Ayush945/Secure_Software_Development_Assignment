package ncl.bank;

public class Beneficiary {
	private double received;
	private boolean lastTransferStatus;

	public void receive(double amount) {
		received += amount;
	}

	public void transferStatus(boolean success) {
		lastTransferStatus = success;
	}

	public boolean getTransferStatus() {
		return lastTransferStatus;
	}
}
