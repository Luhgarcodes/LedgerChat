import json
from typing import TypedDict
from pydantic import BaseModel

mydict ={
    "name": "John",
    "age": 30,
    "city": "New York"
}

print(mydict.get("name", None))
print(mydict.name)