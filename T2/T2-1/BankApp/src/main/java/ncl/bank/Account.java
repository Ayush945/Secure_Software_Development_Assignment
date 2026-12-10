package ncl.bank;

public class Account {
	private double balance;

	public void deposit(double amount) {
		if (amount > 0) {
			balance += amount;
			logTransaction(true);
		} else {
			new ErrorLog().logError("Cannot deposit a non-positive amount.");
		}
	}

	public boolean withdraw(double amount) {
		if (amount <= 0) {
			new ErrorLog().logError("Cannot withdraw a non-positive amount.");
			return false;
		}
		double newAmount = balance - amount;
		if (newAmount > 0) {
			balance = newAmount;
			logTransaction(false);
			return true;
		} else {
			new ErrorLog().logError("Insufficient funds");
			return false;
		}
	}

	private void logTransaction(boolean isDeposit) {
		String t = isDeposit ? "Deposit" : "Withdrawal";
		new TransactionLog().logTransaction(t + " completed. New balance=" + balance);
	}

	public double getBalance() {
		return balance;
	}

	public void setBalance(double newBalance) {
		balance = newBalance;
	}
	
	public void performAccountReview(
	        int reviewCount) {

	    while (balance > 5000) {
	        balance = balance - 100;
	    }

	    reviewCount = applyReview(reviewCount);

	    if (reviewCount >
	            balance / 1000) {

	        new ErrorLog()
	                .logError(
	                    "Account requires review");
	    }
	}

	private int applyReview(int reviewCount) {
		return  reviewCount + 1;
	}
}
