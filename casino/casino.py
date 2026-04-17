import os
import sys

M = 2**64
A = 6364136223846793005 
C = 1442695040888963407 

class SecureEntropyProvider:
    def __init__(self):
        self._internal_seed = int.from_bytes(os.urandom(8), 'big')

    def get_next_block(self):
        self._internal_seed = (self._internal_seed * A + C) % M
        return self._internal_seed >> 40


class DiceTableEngine:
    def __init__(self):
        self.entropy = SecureEntropyProvider()
        self.balance = 200
        self.vip_status = False
        self.entropy_buffer = []
        self._refresh_buffer()

    def _encode_stream(self, data, chunk_size=36):
        if data < chunk_size:
            return [data]
        else:
            return [data % chunk_size] + self._encode_stream(data // chunk_size, chunk_size)

    def _refresh_buffer(self):
        truncated_16bit = self.entropy.get_next_block()
        self.entropy_buffer = self._encode_stream(truncated_16bit)

    def draw_faces(self):
        notice = ""
        if not self.entropy_buffer:
            self._refresh_buffer()
            notice = "\n[*] Dealer scoops up the dice and gives them another shake...\n"
        
        raw_val = self.entropy_buffer.pop()
        
        face_a = (raw_val // 6) + 1
        face_b = (raw_val % 6) + 1
        return face_a, face_b, notice


def main():
    with open("flag.txt", "r") as f:
        FLAG = f.read().strip()

    session = DiceTableEngine()
    
    def out(text):
        print(text)
        sys.stdout.flush()

    out("\n=== VIP Dice Casino ===")
    out("Table bets pay $10 if you win. Miss it and you're down $5.")
    out("VIP table is risky. Guess wrong and your wallet is gone.")

    while True:
        try:
            out(f"\n[Balance: ${session.balance}]")
            out("1. Table Bet ($2)")
            out("2. VIP Bet ($100)")
            out("3. Shop")
            out("4. Leave Casino")
            
            try:
                choice = input("> ").strip()
            except EOFError:
                break

            if not choice:
                continue

            if choice == '1':
                if session.balance < 5:
                    out("[-] Not enough cash to risk a loss.")
                    continue
                
                guess = input("Guess 'odd', 'even', or 'exit': ").strip().lower()
                if guess == 'exit':
                    continue
                if guess not in ['odd', 'even']:
                    out("[-] That guess doesn't make sense.")
                    continue
                
                # entry fee
                session.balance -= 2
                face_a, face_b, notice = session.draw_faces()
                if notice:
                    out(notice)
                
                product = face_a * face_b
                won = (guess == 'odd' and product % 2 != 0) or (guess == 'even' and product % 2 == 0)

                out(f"\n[ROLL] [{face_a}] * [{face_b}] = {product}")
                
                if won:
                    session.balance += 10
                    out("[+] Nice roll. You win $10.")
                else:
                    session.balance -= 3  
                    out("[-] Bad luck. You lose $5 total.")

            elif choice == '2':
                if not session.vip_status:
                    out("[-] VIP access only. Buy a pass first.")
                    continue
                if session.balance < 100:
                    out("[-] You need $100 for a VIP bet.")
                    continue
                
                guess_input = input("Guess the EXACT product (1-36) or 'exit': ").strip().lower()
                if guess_input == 'exit':
                    continue
                
                session.balance -= 100
                face_a, face_b, notice = session.draw_faces()
                if notice:
                    out(notice)
                
                product = face_a * face_b
                out(f"\n[ROLL] [{face_a}] * [{face_b}] = {product}")

                if guess_input == str(product):
                    session.balance += 100000
                    out("[+] JACKPOT! $100,000 added to your balance.")
                else:
                    session.balance = 0
                    out("[-] Wrong guess. The VIP table shows no mercy.")
                    out("[!] You're broke. Security walks you out.")
                    break 

            elif choice == '3':
                out("\n--- Casino Shop ---")
                out("1. VIP Pass ($500)")
                out("2. The Flag ($1,000,000)")
                
                buy_choice = input("Buy (1/2) or 'exit': ").strip().lower()
                
                if buy_choice == '1':
                    if session.balance >= 500:
                        session.balance -= 500
                        session.vip_status = True
                        out("[+] VIP Pass bought. Enjoy the high-stakes table.")
                    else:
                        out("[-] Not enough money.")
                elif buy_choice == '2':
                    if session.balance >= 1000000:
                        out(f"\n[+] FLAG: {FLAG}")
                        out("[*] The vault is empty. Casino's been cleaned out.")
                        break 
                    else:
                        out("[-] Come back when you're actually rich.")

            elif choice == '4':
                out("You leave the casino.")
                break
            else:
                out("[-] Unknown option.")

        except (EOFError, KeyboardInterrupt):
            break

if __name__ == "__main__":
    main()
