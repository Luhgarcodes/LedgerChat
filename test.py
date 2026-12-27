

from pydantic import BaseModel


print("Hello, World!")

class Person(BaseModel):
    name:str
    age:int
    city:str

class Student(BaseModel):
    employeeName:str
    age:int
    city:str


mydict: Person = {
    "name": "John",
    "age": 30,
    "city": "New York"
}


print(isinstance(mydict, Person))