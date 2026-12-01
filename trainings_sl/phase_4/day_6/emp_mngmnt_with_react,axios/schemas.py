from pydantic import BaseModel, ConfigDict, Field


class Employee(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    emp_id: int = Field(gt=0, strict=True)
    ename: str = Field(min_length=2, max_length=100)
    salary: float = Field(ge=0, allow_inf_nan=False, strict=True)
    design: str = Field(min_length=2, max_length=100)


class DeleteResult(BaseModel):
    deleted_count: int
