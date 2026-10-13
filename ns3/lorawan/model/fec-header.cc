/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "fec-header.h"

namespace ns3
{
namespace lorawan
{

NS_OBJECT_ENSURE_REGISTERED(FecHeader);

TypeId
FecHeader::GetTypeId()
{
    static TypeId tid = TypeId("ns3::lorawan::FecHeader")
                            .SetParent<Header>()
                            .SetGroupName("lorawan")
                            .AddConstructor<FecHeader>();
    return tid;
}

TypeId
FecHeader::GetInstanceTypeId() const
{
    return GetTypeId();
}

uint32_t
FecHeader::GetSerializedSize() const
{
    return SERIALIZED_SIZE;
}

void
FecHeader::Serialize(Buffer::Iterator start) const
{
    start.WriteU8(static_cast<uint8_t>(m_type));
    start.WriteHtonU16(m_baseFcnt);
    start.WriteU8(m_windowSize);
}

uint32_t
FecHeader::Deserialize(Buffer::Iterator start)
{
    m_type = static_cast<Type>(start.ReadU8());
    m_baseFcnt = start.ReadNtohU16();
    m_windowSize = start.ReadU8();
    return SERIALIZED_SIZE;
}

void
FecHeader::Print(std::ostream& os) const
{
    os << "FecHeader{type=" << (m_type == SOURCE ? "SOURCE" : "CODED")
       << " base=" << m_baseFcnt << " K=" << static_cast<unsigned>(m_windowSize) << "}";
}

} // namespace lorawan
} // namespace ns3
