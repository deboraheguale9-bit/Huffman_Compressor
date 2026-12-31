
def count_frequencies(filename):
   

    frequencies = [0] * 256

    with open(filename, "rb") as file:
        data = file.read()

    for byte in data:
        frequencies[byte] += 1

    return frequencies



class Node:
    def __init__(self, byte_value=None, frequency=0,
                 left=None, right=None):

        self.byte_value = byte_value
        self.frequency = frequency
        self.left = left
        self.right = right

      
        if byte_value is not None:
            self.min_byte = byte_value
        else:
            self.min_byte = min(left.min_byte, right.min_byte)

    def is_leaf(self):
        return self.left is None and self.right is None


import heapq


def build_huffman_tree(frequencies):

    heap = []

    
    for byte_value in range(256):

        if frequencies[byte_value] > 0:

            node = Node(
                byte_value=byte_value,
                frequency=frequencies[byte_value]
            )

           
            heapq.heappush(
                heap,
                (node.frequency, node.min_byte, node)
            )

   
    if len(heap) == 0:
        return None

    
    while len(heap) > 1:

        
        freq1, min1, left_node = heapq.heappop(heap)
        freq2, min2, right_node = heapq.heappop(heap)

        
        parent = Node(
            frequency=freq1 + freq2,
            left=left_node,
            right=right_node
        )

       
        heapq.heappush(
            heap,
            (parent.frequency, parent.min_byte, parent)
        )

    
    return heapq.heappop(heap)[2]



def generate_codes(root):

    codes = {}

    def traverse(node, current_code):

        
        if node.is_leaf():
            codes[node.byte_value] = current_code
            return

        
        traverse(node.left, current_code + "0")

        
        traverse(node.right, current_code + "1")

    if root is None:
        return codes

   
    if root.is_leaf():
        codes[root.byte_value] = "0"
        return codes

    traverse(root, "")

    return codes



def pack_bits(data, codes):

   
    if len(codes) <= 1:
        return b""

    packed_data = bytearray()

    current_byte = 0
    bit_count = 0

    for byte_value in data:

        code = codes[byte_value]

        for bit in code:

            current_byte = (current_byte << 1) | int(bit)
            bit_count += 1

            
            if bit_count == 8:

                packed_data.append(current_byte)

                current_byte = 0
                bit_count = 0

    
    if bit_count > 0:

        current_byte = current_byte << (8 - bit_count)

        packed_data.append(current_byte)

    return bytes(packed_data)




def compress_file(input_filename, output_filename):

    
    with open(input_filename, "rb") as file:
        data = file.read()

    
    frequencies = count_frequencies(input_filename)

    
    root = build_huffman_tree(frequencies)

    
    codes = generate_codes(root)

    
    payload = pack_bits(data, codes)

    
    k = sum(1 for f in frequencies if f > 0)

    
    header = b"HUF1\n"
    header += str(k).encode("ascii") + b"\n"

    
    for byte_value in range(256):

        if frequencies[byte_value] > 0:

            line = f"{byte_value} {frequencies[byte_value]}\n"
            header += line.encode("ascii")

    
    with open(output_filename, "wb") as file:
        file.write(header)
        file.write(payload)

    
    original_size = len(data)
    archive_size = len(header) + len(payload)

    print("Compression completed!")
    print("Original size:", original_size, "bytes")
    print("Archive size:", archive_size, "bytes")

    if original_size == 0:
        print("Percentage saved: N/A")
    else:
        saved = 100 * (1 - archive_size / original_size)
        print("Percentage saved:", round(saved, 2), "%")

def decompress_file(input_filename, output_filename):
    with open(input_filename, "rb") as file:
        signature = file.readline()

        if signature != b"HUF1\n":
            raise ValueError("Invalid Huffman file signature")

        count_line = file.readline()

        if not count_line:
            raise ValueError("Missing distinct byte count")

        try:
            k = int(count_line)
        except ValueError:
            raise ValueError("Invalid distinct byte count")

        if not 0 <= k <= 256:
            raise ValueError("Distinct byte count must be between 0 and 256")

        frequencies = [0] * 256
        previous_byte = -1

        for _ in range(k):
            line = file.readline()

            if not line:
                raise ValueError("Missing frequency table entry")

            try:
                byte_value, frequency = map(int, line.split())
            except ValueError:
                raise ValueError("Invalid frequency table entry")

            if not 0 <= byte_value <= 255:
                raise ValueError("Invalid byte value")

            if frequency <= 0:
                raise ValueError("Frequency must be positive")

            if byte_value <= previous_byte:
                raise ValueError("Frequency table must be in ascending byte order")

            frequencies[byte_value] = frequency
            previous_byte = byte_value

        payload = file.read()

    total_bytes = sum(frequencies)
    root = build_huffman_tree(frequencies)

    if root is None:
        if payload:
            raise ValueError("Empty archive must not contain a payload")

        decoded_data = b""

    elif root.is_leaf():
        if payload:
            raise ValueError("Single-byte archive must not contain a payload")

        decoded_data = bytes([root.byte_value]) * total_bytes

    else:
        decoded_data = bytearray()
        current_node = root

        for byte in payload:
            for bit_position in range(7, -1, -1):
                bit = (byte >> bit_position) & 1

                if bit == 0:
                    current_node = current_node.left
                else:
                    current_node = current_node.right

                if current_node is None:
                    raise ValueError("Invalid compressed payload")

                if current_node.is_leaf():
                    decoded_data.append(current_node.byte_value)
                    current_node = root

                    if len(decoded_data) == total_bytes:
                        break

            if len(decoded_data) == total_bytes:
                break

        if len(decoded_data) != total_bytes:
            raise ValueError("Compressed payload ended before decoding finished")

    with open(output_filename, "wb") as output:
        output.write(decoded_data)

    print("Decompression completed!")

import sys

if __name__ == "__main__":

    if len(sys.argv) != 4:
        print("Usage:")
        print("python3 huff.py compress input.txt output.huf")
        print("python3 huff.py decompress output.huf restored.txt")
        sys.exit(1)

    operation = sys.argv[1]
    input_filename = sys.argv[2]
    output_filename = sys.argv[3]

    try:
        if operation == "compress":
            compress_file(input_filename, output_filename)

        elif operation == "decompress":
            decompress_file(input_filename, output_filename)

        else:
            raise ValueError("Invalid operation. Use compress or decompress.")

    except (OSError, ValueError) as error:
        print("Error:", error)
        sys.exit(1)

