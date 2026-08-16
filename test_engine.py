from engine.signal_engine import SignalEngine
import random


prices = []

price = 60000

for i in range(200):
    price += random.uniform(-100,100)
    prices.append(price)


engine = SignalEngine()

result = engine.analyze(prices)


print(result)