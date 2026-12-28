import json
from datetime import timezone,datetime
from typing import TypedDict
from pydantic import BaseModel

mydict ={
    "name": "John",
    "age": 30,
    "city": "New York"
}

print(mydict.get("name", None))
# print(mydict.name)
print(timezone.utc)
print(datetime.now(timezone.utc))