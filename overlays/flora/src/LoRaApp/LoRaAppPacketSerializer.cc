//
// Minimal serializer for LoRaAppPacket.
// Required by INET 4.4's chunk system when multiple gateways receive the same
// transmission (implicit chunk serialization path).
//
// chunkLength is set to B(dataSize) (default 10B). Serializer must emit
// exactly that many bytes.
//

#include <cstring>
#include <algorithm>
#include "inet/common/packet/serializer/ChunkSerializerRegistry.h"
#include "inet/common/packet/serializer/FieldsChunkSerializer.h"
#include "LoRaApp/LoRaAppPacket_m.h"

namespace flora {

using namespace inet;

static inline uint64_t appDoubleToU64(double v) {
    uint64_t bits; std::memcpy(&bits, &v, 8); return bits;
}
static inline double appU64ToDouble(uint64_t bits) {
    double v; std::memcpy(&v, &bits, 8); return v;
}

class LoRaAppPacketSerializer : public FieldsChunkSerializer {
  protected:
    virtual void serialize(MemoryOutputStream &stream, const Ptr<const Chunk> &chunk) const override;
    virtual const Ptr<Chunk> deserialize(MemoryInputStream &stream) const override;
  public:
    LoRaAppPacketSerializer() : FieldsChunkSerializer() {}
};

Register_Serializer(LoRaAppPacket, LoRaAppPacketSerializer);

void LoRaAppPacketSerializer::serialize(MemoryOutputStream &stream, const Ptr<const Chunk> &chunk) const
{
    const auto &pkt = staticPtrCast<const LoRaAppPacket>(chunk);
    auto chunkLen = B(pkt->getChunkLength()).get();

    MemoryOutputStream tmp;
    tmp.writeUint8(pkt->getMsgType());
    tmp.writeUint32Be(pkt->getSampleMeasurement());
    const auto &opts = pkt->getOptions();
    tmp.writeUint64Be(appDoubleToU64(opts.getLoRaTP()));
    tmp.writeUint64Be(appDoubleToU64(opts.getLoRaCF()));
    tmp.writeUint8(static_cast<uint8_t>(static_cast<int8_t>(opts.getLoRaSF())));
    tmp.writeUint64Be(appDoubleToU64(opts.getLoRaBW()));
    tmp.writeUint8(static_cast<uint8_t>(static_cast<int8_t>(opts.getLoRaCR())));
    tmp.writeUint8(opts.getUseHeader() ? 1 : 0);
    tmp.writeUint8(opts.getADRACKReq() ? 1 : 0);
    tmp.writeUint8(static_cast<uint8_t>(static_cast<int8_t>(opts.getLoRaNbTrans())));

    auto &data = tmp.getData();
    size_t written = data.size();
    for (size_t i = 0; i < (size_t)chunkLen; i++)
        stream.writeUint8(i < written ? data[i] : 0);
}

const Ptr<Chunk> LoRaAppPacketSerializer::deserialize(MemoryInputStream &stream) const
{
    auto pkt = makeShared<LoRaAppPacket>();

    size_t avail = B(stream.getRemainingLength()).get();
    std::vector<uint8_t> buf(avail);
    for (size_t i = 0; i < avail; i++)
        buf[i] = stream.readUint8();

    MemoryInputStream tmp(buf.data(), B(avail));
    if (tmp.getRemainingLength() >= B(1)) pkt->setMsgType(tmp.readUint8()); else return pkt;
    if (tmp.getRemainingLength() >= B(4)) pkt->setSampleMeasurement(tmp.readUint32Be()); else return pkt;
    LoRaOptions opts;
    if (tmp.getRemainingLength() >= B(8)) opts.setLoRaTP(appU64ToDouble(tmp.readUint64Be())); else { pkt->setOptions(opts); return pkt; }
    if (tmp.getRemainingLength() >= B(8)) opts.setLoRaCF(appU64ToDouble(tmp.readUint64Be())); else { pkt->setOptions(opts); return pkt; }
    if (tmp.getRemainingLength() >= B(1)) opts.setLoRaSF(static_cast<int8_t>(tmp.readUint8())); else { pkt->setOptions(opts); return pkt; }
    if (tmp.getRemainingLength() >= B(8)) opts.setLoRaBW(appU64ToDouble(tmp.readUint64Be())); else { pkt->setOptions(opts); return pkt; }
    if (tmp.getRemainingLength() >= B(1)) opts.setLoRaCR(static_cast<int8_t>(tmp.readUint8())); else { pkt->setOptions(opts); return pkt; }
    if (tmp.getRemainingLength() >= B(1)) opts.setUseHeader(tmp.readUint8() != 0); else { pkt->setOptions(opts); return pkt; }
    if (tmp.getRemainingLength() >= B(1)) opts.setADRACKReq(tmp.readUint8() != 0); else { pkt->setOptions(opts); return pkt; }
    if (tmp.getRemainingLength() >= B(1)) opts.setLoRaNbTrans(static_cast<int8_t>(tmp.readUint8()));
    pkt->setOptions(opts);
    return pkt;
}

} // namespace flora
