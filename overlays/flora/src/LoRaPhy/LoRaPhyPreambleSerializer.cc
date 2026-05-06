//
// Minimal serializer for LoRaPhyPreamble.
// Required by INET 4.4's chunk system when multiple gateways receive the same
// transmission (implicit chunk serialization path).
//
// chunkLength is set to b(16) = 2 bytes in LoRaRadio.cc. The serializer must
// emit exactly that many bytes (truncating/padding as needed).
//

#include <cstring>
#include <algorithm>
#include "inet/common/packet/serializer/ChunkSerializerRegistry.h"
#include "inet/common/packet/serializer/FieldsChunkSerializer.h"
#include "LoRaPhy/LoRaPhyPreamble_m.h"

namespace flora {

using namespace inet;

static inline uint64_t preambleDoubleToU64(double v) {
    uint64_t bits; std::memcpy(&bits, &v, 8); return bits;
}
static inline double preambleU64ToDouble(uint64_t bits) {
    double v; std::memcpy(&v, &bits, 8); return v;
}

class LoRaPhyPreambleSerializer : public FieldsChunkSerializer {
  protected:
    virtual void serialize(MemoryOutputStream &stream, const Ptr<const Chunk> &chunk) const override;
    virtual const Ptr<Chunk> deserialize(MemoryInputStream &stream) const override;
  public:
    LoRaPhyPreambleSerializer() : FieldsChunkSerializer() {}
};

Register_Serializer(LoRaPhyPreamble, LoRaPhyPreambleSerializer);

void LoRaPhyPreambleSerializer::serialize(MemoryOutputStream &stream, const Ptr<const Chunk> &chunk) const
{
    const auto &preamble = staticPtrCast<const LoRaPhyPreamble>(chunk);
    auto chunkLen = b(preamble->getChunkLength()).get() / 8; // bytes (may be fractional — round up)
    if (b(preamble->getChunkLength()).get() % 8 != 0)
        chunkLen++;

    MemoryOutputStream tmp;
    tmp.writeUint64Be(static_cast<uint64_t>(preamble->getCenterFrequency().get()));
    tmp.writeUint64Be(static_cast<uint64_t>(preamble->getBandwidth().get()));
    tmp.writeUint8(preamble->getSpreadFactor());
    tmp.writeUint64Be(preambleDoubleToU64(preamble->getPower().get()));
    tmp.writeUint8(preamble->getUseHeader() ? 1 : 0);
    tmp.writeUint8(preamble->getCodeRendundance());
    tmp.writeMacAddress(preamble->getReceiverAddress());

    auto &data = tmp.getData();
    size_t written = data.size();
    for (size_t i = 0; i < (size_t)chunkLen; i++)
        stream.writeUint8(i < written ? data[i] : 0);
}

const Ptr<Chunk> LoRaPhyPreambleSerializer::deserialize(MemoryInputStream &stream) const
{
    auto preamble = makeShared<LoRaPhyPreamble>();

    size_t avail = B(stream.getRemainingLength()).get();
    std::vector<uint8_t> buf(avail);
    for (size_t i = 0; i < avail; i++)
        buf[i] = stream.readUint8();

    MemoryInputStream tmp(buf.data(), B(avail));
    if (tmp.getRemainingLength() >= B(8)) preamble->setCenterFrequency(Hz(static_cast<double>(tmp.readUint64Be()))); else return preamble;
    if (tmp.getRemainingLength() >= B(8)) preamble->setBandwidth(Hz(static_cast<double>(tmp.readUint64Be()))); else return preamble;
    if (tmp.getRemainingLength() >= B(1)) preamble->setSpreadFactor(tmp.readUint8()); else return preamble;
    if (tmp.getRemainingLength() >= B(8)) preamble->setPower(W(preambleU64ToDouble(tmp.readUint64Be()))); else return preamble;
    if (tmp.getRemainingLength() >= B(1)) preamble->setUseHeader(tmp.readUint8() != 0); else return preamble;
    if (tmp.getRemainingLength() >= B(1)) preamble->setCodeRendundance(tmp.readUint8()); else return preamble;
    if (tmp.getRemainingLength() >= B(6)) preamble->setReceiverAddress(tmp.readMacAddress());

    return preamble;
}

} // namespace flora
