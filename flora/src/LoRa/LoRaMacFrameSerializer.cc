//
// Minimal serializer for LoRaMacFrame.
// Required by INET 4.4's chunk system when multiple gateways receive the same
// transmission (implicit chunk serialization path).
//
// The serialized byte count MUST equal getChunkLength() (set by LoRaMac to
// headerLength, default 17B from CsmaCaMac). We write all fields into a
// temporary buffer and then emit exactly chunkLength bytes (truncating or
// zero-padding as needed). The deserialization mirrors this.
//

#include <cstring>
#include <algorithm>
#include "inet/common/packet/serializer/ChunkSerializerRegistry.h"
#include "inet/common/packet/serializer/FieldsChunkSerializer.h"
#include "LoRa/LoRaMacFrame_m.h"

namespace flora {

using namespace inet;

static inline uint64_t doubleToUint64(double v) {
    uint64_t bits; std::memcpy(&bits, &v, 8); return bits;
}
static inline double uint64ToDouble(uint64_t bits) {
    double v; std::memcpy(&v, &bits, 8); return v;
}

class LoRaMacFrameSerializer : public FieldsChunkSerializer {
  protected:
    virtual void serialize(MemoryOutputStream &stream, const Ptr<const Chunk> &chunk) const override;
    virtual const Ptr<Chunk> deserialize(MemoryInputStream &stream) const override;
  public:
    LoRaMacFrameSerializer() : FieldsChunkSerializer() {}
};

Register_Serializer(LoRaMacFrame, LoRaMacFrameSerializer);

void LoRaMacFrameSerializer::serialize(MemoryOutputStream &stream, const Ptr<const Chunk> &chunk) const
{
    const auto &frame = staticPtrCast<const LoRaMacFrame>(chunk);
    auto chunkLen = B(frame->getChunkLength()).get(); // declared length in bytes

    // Serialize all fields into a temp buffer
    MemoryOutputStream tmp;
    tmp.writeMacAddress(frame->getTransmitterAddress());
    tmp.writeMacAddress(frame->getReceiverAddress());
    tmp.writeUint32Be(frame->getSequenceNumber());
    tmp.writeUint64Be(doubleToUint64(frame->getLoRaTP()));
    tmp.writeUint64Be(static_cast<uint64_t>(frame->getLoRaCF().get()));
    tmp.writeUint32Be(static_cast<uint32_t>(frame->getLoRaBW().get()));
    tmp.writeUint8(frame->getLoRaSF());
    tmp.writeUint8(frame->getLoRaCR());
    tmp.writeUint8(frame->getLoRaUseHeader() ? 1 : 0);
    tmp.writeUint64Be(doubleToUint64(frame->getRSSI()));
    tmp.writeUint64Be(doubleToUint64(frame->getSNIR()));
    tmp.writeUint8(frame->getMType());
    tmp.writeUint8(frame->getAck() ? 1 : 0);

    // Write exactly chunkLen bytes: truncate or zero-pad
    auto &data = tmp.getData();
    size_t written = data.size();
    for (size_t i = 0; i < (size_t)chunkLen; i++)
        stream.writeUint8(i < written ? data[i] : 0);
}

const Ptr<Chunk> LoRaMacFrameSerializer::deserialize(MemoryInputStream &stream) const
{
    auto frame = makeShared<LoRaMacFrame>();

    // Read into a temp buffer so we know exact boundaries
    size_t avail = B(stream.getRemainingLength()).get();
    std::vector<uint8_t> buf(avail);
    for (size_t i = 0; i < avail; i++)
        buf[i] = stream.readUint8();

    // Parse from buffer using a temp stream
    MemoryInputStream tmp(buf.data(), B(avail));
    if (tmp.getRemainingLength() >= B(6)) frame->setTransmitterAddress(tmp.readMacAddress()); else return frame;
    if (tmp.getRemainingLength() >= B(6)) frame->setReceiverAddress(tmp.readMacAddress()); else return frame;
    if (tmp.getRemainingLength() >= B(4)) frame->setSequenceNumber(tmp.readUint32Be()); else return frame;
    if (tmp.getRemainingLength() >= B(8)) frame->setLoRaTP(uint64ToDouble(tmp.readUint64Be())); else return frame;
    if (tmp.getRemainingLength() >= B(8)) frame->setLoRaCF(Hz(static_cast<double>(tmp.readUint64Be()))); else return frame;
    if (tmp.getRemainingLength() >= B(4)) frame->setLoRaBW(Hz(static_cast<double>(tmp.readUint32Be()))); else return frame;
    if (tmp.getRemainingLength() >= B(1)) frame->setLoRaSF(tmp.readUint8()); else return frame;
    if (tmp.getRemainingLength() >= B(1)) frame->setLoRaCR(tmp.readUint8()); else return frame;
    if (tmp.getRemainingLength() >= B(1)) frame->setLoRaUseHeader(tmp.readUint8() != 0); else return frame;
    if (tmp.getRemainingLength() >= B(8)) frame->setRSSI(uint64ToDouble(tmp.readUint64Be())); else return frame;
    if (tmp.getRemainingLength() >= B(8)) frame->setSNIR(uint64ToDouble(tmp.readUint64Be())); else return frame;
    if (tmp.getRemainingLength() >= B(1)) frame->setMType(tmp.readUint8()); else return frame;
    if (tmp.getRemainingLength() >= B(1)) frame->setAck(tmp.readUint8() != 0);

    return frame;
}

} // namespace flora
