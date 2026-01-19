from currency_converter import CurrencyConverter

cc = CurrencyConverter('https://kr.investing.com/currencies/usd-krw')
print(cc.convert(1, 'USD', "KRW"))