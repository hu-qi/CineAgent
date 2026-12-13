from typing import Literal
from pydantic import BaseModel, Field, model_validator

class CreativeRequest(BaseModel):
    app: Literal["shotpilot","homeecho"]
    idea: str = Field(default="", max_length=1500)
    hometown: str = Field(default="", max_length=100)
    landmark: str = Field(default="", max_length=200)
    dialect: str = Field(default="", max_length=200)
    memory: str = Field(default="", max_length=1500)
    recipient: str = Field(default="", max_length=80)
    message: str = Field(default="", max_length=300)
    sender: str = Field(default="", max_length=80)
    season: str = Field(default="", max_length=100)
    era: str = Field(default="", max_length=100)
    mood: str = Field(default="温暖", max_length=100)
    style: str = Field(default="自然光纪实", max_length=100)
    genre: str = Field(default="剧情短片", max_length=100)
    duration: Literal[15,20,25,30] = 20
    ratio: Literal["16:9","9:16","1:1"] = "16:9"

    @model_validator(mode="after")
    def required_input(self):
        if self.app == "shotpilot" and not self.idea.strip():
            raise ValueError("请输入创意")
        if self.app == "homeecho" and not any(x.strip() for x in (self.landmark,self.dialect,self.memory)):
            raise ValueError("地标、方言、记忆至少填写一项")
        return self

class Shot(BaseModel):
    id: str = Field(pattern=r"^S[0-9]{2}$")
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    purpose: str
    scene: str
    subject: str
    action: str
    framing: str
    camera: str
    angle: str
    lens: str
    movement: str
    composition: str
    depth: str
    lighting: str
    temperature: str
    palette: str
    layers: str
    sound: str
    voiceover: str
    transition: str
    continuity: str
    negative: str

class FilmIR(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    title: str
    brief: str
    treatment: str
    screenplay: str
    character_bible: str
    scene_bible: str
    style_bible: str
    continuity_bible: str
    authenticity: str
    shots: list[Shot] = Field(min_length=1,max_length=8)

    def check_timeline(self, duration: int):
        cursor = 0
        ids = set()
        for s in self.shots:
            if s.id in ids or s.start != cursor or s.end <= s.start:
                raise ValueError("镜头 ID 重复或时间轴不连续")
            ids.add(s.id)
            cursor = s.end
        if cursor != duration:
            raise ValueError("镜头总时长不等于计划时长")
        return self

class RevisionRequest(BaseModel):
    note: str = Field(min_length=1,max_length=1000)
    shot_ids: list[str] = Field(min_length=1,max_length=8)

class Approval(BaseModel):
    plan_hash: str
    confirm: Literal[True]

class EditRequest(BaseModel):
    film: FilmIR

class Rollback(BaseModel):
    version: int = Field(ge=1)
