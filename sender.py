import socket
import random
import sys

# ---------------------------
# Helper functions
# ---------------------------

def read_binary_file(filename):
    with open(filename, 'r') as f:
        data = f.readline().strip()
    if any(c not in '01' for c in data):
        raise ValueError("Input file must contain only 0s and 1s")
    return data

def binary_to_words(data, word_size=16):
    words = []
    for i in range(0, len(data), word_size):
        word = data[i:i+word_size]
        if len(word) < word_size:
            word += '0' * (word_size - len(word))
        words.append(word)
    return words

def ones_complement_sum(w1, w2):
    word_size = max(len(w1), len(w2))
    w1 = w1.rjust(word_size, '0')
    w2 = w2.rjust(word_size, '0')

    result = ''
    carry = 0
    for i in reversed(range(word_size)):
        bit_sum = int(w1[i]) + int(w2[i]) + carry
        result = str(bit_sum % 2) + result
        carry = bit_sum // 2
    if carry:
        result = ones_complement_sum(result, '0'*(word_size-1)+'1')
    return result

def calculate_checksum(data_words):
    if not data_words:
        return '0'*16
    sum_result = data_words[0]
    for word in data_words[1:]:
        sum_result = ones_complement_sum(sum_result, word)
    checksum = ''.join('1' if bit=='0' else '0' for bit in sum_result)
    return checksum

def crc_division(data, polynomial):
    augmented = data + '0'*(len(polynomial)-1)
    temp = list(augmented)
    for i in range(len(temp) - len(polynomial) + 1):
        if temp[i] == '1':
            for j in range(len(polynomial)):
                temp[i+j] = '0' if temp[i+j] == polynomial[j] else '1'
    remainder = ''.join(temp[-(len(polynomial)-1):])
    return remainder

# ---------------------------
# Error Injection
# ---------------------------

def inject_error(frame_data):
    data = list(frame_data)
    length = len(data)
    error_types = ['single_bit', 'two_isolated', 'odd_number', 'burst']
    error_type = random.choice(error_types)

    if error_type == 'single_bit':
        pos = random.randrange(length)
        data[pos] = '1' if data[pos]=='0' else '0'
    elif error_type == 'two_isolated' and length >= 2:
        pos1 = random.randrange(length-1)
        pos2 = random.randrange(pos1+1, length)
        data[pos1] = '1' if data[pos1]=='0' else '0'
        data[pos2] = '1' if data[pos2]=='0' else '0'
    elif error_type == 'odd_number':
        positions = list(range(length))
        random.shuffle(positions)
        for i in positions[:3]:
            data[i] = '1' if data[i]=='0' else '0'
    elif error_type == 'burst':
        burst_length = random.randint(2, min(32, length))
        start_pos = random.randint(0, length-burst_length)
        for i in range(start_pos, start_pos+burst_length):
            data[i] = '1' if data[i]=='0' else '0'
    return ''.join(data), error_type

# ---------------------------
# Automated Sender
# ---------------------------

def sender(filename, receiver_ip='127.0.0.1', receiver_port=6000):
    data_bits = read_binary_file(filename)

    FRAME_BYTES = 64
    FRAME_BITS = FRAME_BYTES * 8
    HEADER_BITS = 8  # sequence number

    # Define schemes
    schemes = [
        ('checksum', ''),
        ('CRC-8', '110010101'),
        ('CRC-10', '11000110011'),
        ('CRC-16', '11000000000000101'),
        ('CRC-32', '100000100110000010001110110110111')
    ]

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((receiver_ip, receiver_port))
        print(f"Sender: Connected to {receiver_ip}:{receiver_port}")

        # Loop through schemes
        for scheme_name, polynomial in schemes:
            print(f"\n=== Sending frames using scheme: {scheme_name} ===")
            TRAILER_BITS = 16 if scheme_name=='checksum' else len(polynomial)-1

            for seq_num, i in enumerate(range(0, len(data_bits), FRAME_BITS)):
                chunk = data_bits[i:i+FRAME_BITS]
                if len(chunk) < FRAME_BITS:
                    chunk += '0'*(FRAME_BITS - len(chunk))

                header = format(seq_num % 256, '08b')

                if scheme_name == 'checksum':
                    trailer = calculate_checksum(binary_to_words(chunk))
                else:
                    trailer = crc_division(chunk, polynomial)

                frame = header + chunk + trailer
                frame_with_error, error_type = inject_error(frame)

                s.sendall(frame_with_error.encode())
                print(f"Frame Seq {seq_num}, Scheme {scheme_name}, Error: {error_type}")

        print("\nSender: All frames sent successfully.")

# ---------------------------
# Main
# ---------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <input_file>")
        sys.exit(1)

    filename = sys.argv[1]
    sender(filename)
