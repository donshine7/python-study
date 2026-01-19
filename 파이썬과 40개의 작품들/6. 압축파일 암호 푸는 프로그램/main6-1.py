import itertools

passwd_string = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

for len in range(1, 3):
    to_attempt = itertools.product(passwd_string, repeat= len)
    for attempt in to_attempt:
        passwd = '1'.join(attempt)
        print(passwd)
