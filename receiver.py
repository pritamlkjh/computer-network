import socket

# ---------------------------
# Helper functions
# ---------------------------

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
# Receiver (matches 64-byte frames)
# ---------------------------

def receiver(host='0.0.0.0', port=6000):
    TOTAL_FRAME_BYTES = 64
    HEADER_BITS = 8  # 1 byte

    schemes = [
        ('checksum', '', 16),
        ('CRC-8', '110010101', 7),
        ('CRC-10', '11000110011', 10),
        ('CRC-16', '11000000000000101', 16),
        ('CRC-32', '100000100110000010001110110110111', 32)
    ]

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, port))
        s.listen(1)
        print(f"Receiver: Listening on {host}:{port}...")
        conn, addr = s.accept()
        with conn:
            print(f"Receiver: Connected by {addr}")
            data = b''
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
            data_bits = data.decode()
            print(f"Receiver: Total bits received: {len(data_bits)}")

            # Check each scheme
            for scheme_name, polynomial, trailer_bits in schemes:
                print(f"\n=== Checking frames using scheme: {scheme_name} ===")
                frame_data_bits = TOTAL_FRAME_BYTES*8 - HEADER_BITS - trailer_bits
                index = 0
                frame_num = 0
                while index + TOTAL_FRAME_BYTES*8 <= len(data_bits):
                    frame_num += 1
                    frame = data_bits[index : index + TOTAL_FRAME_BYTES*8]
                    header = frame[:HEADER_BITS]
                    frame_data = frame[HEADER_BITS:HEADER_BITS+frame_data_bits]
                    trailer = frame[-trailer_bits:]
                    seq_num = int(header,2)

                    if scheme_name == 'checksum':
                        calc_trailer = calculate_checksum(binary_to_words(frame_data))
                        calc_trailer = calc_trailer[:trailer_bits]
                    else:
                        calc_trailer = crc_division(frame_data, polynomial)
                        calc_trailer = calc_trailer[:trailer_bits]

                    valid = (calc_trailer == trailer)
                    status = 'CORRECT' if valid else 'CORRUPTED'
                    print(f"Frame {frame_num} (Seq {seq_num}): {status}")

                    index += TOTAL_FRAME_BYTES*8

# ---------------------------
# Main
# ---------------------------

if __name__ == "__main__":
    receiver()
