def add(a, b): return a + b
def subtract(a, b): return a - b
def multiply(a, b): return a * b
def divide(a, b):
    if b == 0:
        raise ValueError("Dělení nulou není povoleno")
    return a / b

def main():
    print("=== Jednoduchá kalkulačka ===")
    print("Operace: + - * /  |  'q' = konec\n")

    while True:
        user_input = input("Zadejte výraz (např. 3 + 4): ").strip()
        if user_input.lower() == 'q':
            print("Konec.")
            break

        parts = user_input.split()
        if len(parts) != 3:
            print("Chyba: zadejte ve formátu: číslo operátor číslo\n")
            continue

        try:
            a, op, b = float(parts[0]), parts[1], float(parts[2])
        except ValueError:
            print("Chyba: neplatné číslo\n")
            continue

        try:
            if op == '+':   result = add(a, b)
            elif op == '-': result = subtract(a, b)
            elif op == '*': result = multiply(a, b)
            elif op == '/': result = divide(a, b)
            else:
                print(f"Chyba: neznámá operace '{op}'\n")
                continue
            print(f"Výsledek: {a} {op} {b} = {result}\n")
        except ValueError as e:
            print(f"Chyba: {e}\n")

if __name__ == "__main__":
    main()
