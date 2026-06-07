from pydantic import BaseModel


class ModuleConfig(BaseModel):
    name: str
    source_folder: str
    base_url: str


class ViolenceStreamConfig(BaseModel):
    stream_key: str
    name: str
    script: str
    rtsp_url: str


MODULES: dict[str, ModuleConfig] = {
    "helmet": ModuleConfig(
        name="Helmet Detection Camera 13",
        source_folder="HELMET-192.168.1.13",
        base_url="http://127.0.0.1:8101",
    ),
    "fire_smoke": ModuleConfig(
        name="Fire and Smoke Detection",
        source_folder="FIRE-SMOKE-192.168.1.46",
        base_url="http://127.0.0.1:8102",
    ),
    "intrusion": ModuleConfig(
        name="Intrusion Detection",
        source_folder="INTRUSION-10.147.31.239",
        base_url="http://127.0.0.1:8103",
    ),
    "speed": ModuleConfig(
        name="Speed Detection",
        source_folder="SPEED-10.147.31.229",
        base_url="http://127.0.0.1:8104",
    ),
    "violence": ModuleConfig(
        name="Violence Detection",
        source_folder="VIOLENCE-10.147.31.175",
        base_url="http://127.0.0.1:8105",
    ),
}


VIOLENCE_STREAMS: list[ViolenceStreamConfig] = [
    ViolenceStreamConfig(
        stream_key="violence_main",
        name="Violence Stream Main",
        script="test.py",
        rtsp_url="rtsp://admin:jay%402024@10.147.31.175:554/Streaming/Channels/101",
    ),
    ViolenceStreamConfig(
        stream_key="violence_crowd",
        name="Violence Crowd Stream",
        script="crowd_violence.py",
        rtsp_url="rtsp://admin:jay%402024@10.147.31.175:554/Streaming/Channels/101",
    ),
]
