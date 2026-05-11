//
// Generated file, do not edit! Created by opp_msgtool 6.2 from LoRaApp/LoRaAppPacket.msg.
//

// Disable warnings about unused variables, empty switch stmts, etc:
#ifdef _MSC_VER
#  pragma warning(disable:4101)
#  pragma warning(disable:4065)
#endif

#if defined(__clang__)
#  pragma clang diagnostic ignored "-Wshadow"
#  pragma clang diagnostic ignored "-Wconversion"
#  pragma clang diagnostic ignored "-Wunused-parameter"
#  pragma clang diagnostic ignored "-Wc++98-compat"
#  pragma clang diagnostic ignored "-Wunreachable-code-break"
#  pragma clang diagnostic ignored "-Wold-style-cast"
#elif defined(__GNUC__)
#  pragma GCC diagnostic ignored "-Wshadow"
#  pragma GCC diagnostic ignored "-Wconversion"
#  pragma GCC diagnostic ignored "-Wunused-parameter"
#  pragma GCC diagnostic ignored "-Wold-style-cast"
#  pragma GCC diagnostic ignored "-Wsuggest-attribute=noreturn"
#  pragma GCC diagnostic ignored "-Wfloat-conversion"
#endif

#include <iostream>
#include <sstream>
#include <memory>
#include <type_traits>
#include "LoRaAppPacket_m.h"

namespace omnetpp {

// Template pack/unpack rules. They are declared *after* a1l type-specific pack functions for multiple reasons.
// They are in the omnetpp namespace, to allow them to be found by argument-dependent lookup via the cCommBuffer argument

// Packing/unpacking an std::vector
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::vector<T,A>& v)
{
    int n = v.size();
    doParsimPacking(buffer, n);
    for (int i = 0; i < n; i++)
        doParsimPacking(buffer, v[i]);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::vector<T,A>& v)
{
    int n;
    doParsimUnpacking(buffer, n);
    v.resize(n);
    for (int i = 0; i < n; i++)
        doParsimUnpacking(buffer, v[i]);
}

// Packing/unpacking an std::list
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::list<T,A>& l)
{
    doParsimPacking(buffer, (int)l.size());
    for (typename std::list<T,A>::const_iterator it = l.begin(); it != l.end(); ++it)
        doParsimPacking(buffer, (T&)*it);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::list<T,A>& l)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        l.push_back(T());
        doParsimUnpacking(buffer, l.back());
    }
}

// Packing/unpacking an std::set
template<typename T, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::set<T,Tr,A>& s)
{
    doParsimPacking(buffer, (int)s.size());
    for (typename std::set<T,Tr,A>::const_iterator it = s.begin(); it != s.end(); ++it)
        doParsimPacking(buffer, *it);
}

template<typename T, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::set<T,Tr,A>& s)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        T x;
        doParsimUnpacking(buffer, x);
        s.insert(x);
    }
}

// Packing/unpacking an std::map
template<typename K, typename V, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::map<K,V,Tr,A>& m)
{
    doParsimPacking(buffer, (int)m.size());
    for (typename std::map<K,V,Tr,A>::const_iterator it = m.begin(); it != m.end(); ++it) {
        doParsimPacking(buffer, it->first);
        doParsimPacking(buffer, it->second);
    }
}

template<typename K, typename V, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::map<K,V,Tr,A>& m)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        K k; V v;
        doParsimUnpacking(buffer, k);
        doParsimUnpacking(buffer, v);
        m[k] = v;
    }
}

// Default pack/unpack function for arrays
template<typename T>
void doParsimArrayPacking(omnetpp::cCommBuffer *b, const T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimPacking(b, t[i]);
}

template<typename T>
void doParsimArrayUnpacking(omnetpp::cCommBuffer *b, T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimUnpacking(b, t[i]);
}

// Default rule to prevent compiler from choosing base class' doParsimPacking() function
template<typename T>
void doParsimPacking(omnetpp::cCommBuffer *, const T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimPacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

template<typename T>
void doParsimUnpacking(omnetpp::cCommBuffer *, T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimUnpacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

}  // namespace omnetpp

namespace flora {

Register_Enum(flora::AppPacketType, (flora::AppPacketType::JOIN_REQUEST, flora::AppPacketType::JOIN_REPLY, flora::AppPacketType::DATA, flora::AppPacketType::TXCONFIG));

LoRaOptions::LoRaOptions()
{
}

LoRaOptions::LoRaOptions(const LoRaOptions& other)
{
    copy(other);
}

LoRaOptions::~LoRaOptions()
{
}

LoRaOptions& LoRaOptions::operator=(const LoRaOptions& other)
{
    if (this == &other) return *this;
    copy(other);
    return *this;
}

void LoRaOptions::copy(const LoRaOptions& other)
{
    this->LoRaTP = other.LoRaTP;
    this->LoRaCF = other.LoRaCF;
    this->LoRaSF = other.LoRaSF;
    this->LoRaBW = other.LoRaBW;
    this->LoRaCR = other.LoRaCR;
    this->UseHeader = other.UseHeader;
    this->ADRACKReq = other.ADRACKReq;
    this->LoRaNbTrans = other.LoRaNbTrans;
}

void LoRaOptions::parsimPack(omnetpp::cCommBuffer *b) const
{
    doParsimPacking(b,this->LoRaTP);
    doParsimPacking(b,this->LoRaCF);
    doParsimPacking(b,this->LoRaSF);
    doParsimPacking(b,this->LoRaBW);
    doParsimPacking(b,this->LoRaCR);
    doParsimPacking(b,this->UseHeader);
    doParsimPacking(b,this->ADRACKReq);
    doParsimPacking(b,this->LoRaNbTrans);
}

void LoRaOptions::parsimUnpack(omnetpp::cCommBuffer *b)
{
    doParsimUnpacking(b,this->LoRaTP);
    doParsimUnpacking(b,this->LoRaCF);
    doParsimUnpacking(b,this->LoRaSF);
    doParsimUnpacking(b,this->LoRaBW);
    doParsimUnpacking(b,this->LoRaCR);
    doParsimUnpacking(b,this->UseHeader);
    doParsimUnpacking(b,this->ADRACKReq);
    doParsimUnpacking(b,this->LoRaNbTrans);
}

double LoRaOptions::getLoRaTP() const
{
    return this->LoRaTP;
}

void LoRaOptions::setLoRaTP(double LoRaTP)
{
    this->LoRaTP = LoRaTP;
}

double LoRaOptions::getLoRaCF() const
{
    return this->LoRaCF;
}

void LoRaOptions::setLoRaCF(double LoRaCF)
{
    this->LoRaCF = LoRaCF;
}

int LoRaOptions::getLoRaSF() const
{
    return this->LoRaSF;
}

void LoRaOptions::setLoRaSF(int LoRaSF)
{
    this->LoRaSF = LoRaSF;
}

double LoRaOptions::getLoRaBW() const
{
    return this->LoRaBW;
}

void LoRaOptions::setLoRaBW(double LoRaBW)
{
    this->LoRaBW = LoRaBW;
}

int LoRaOptions::getLoRaCR() const
{
    return this->LoRaCR;
}

void LoRaOptions::setLoRaCR(int LoRaCR)
{
    this->LoRaCR = LoRaCR;
}

bool LoRaOptions::getUseHeader() const
{
    return this->UseHeader;
}

void LoRaOptions::setUseHeader(bool UseHeader)
{
    this->UseHeader = UseHeader;
}

bool LoRaOptions::getADRACKReq() const
{
    return this->ADRACKReq;
}

void LoRaOptions::setADRACKReq(bool ADRACKReq)
{
    this->ADRACKReq = ADRACKReq;
}

int LoRaOptions::getLoRaNbTrans() const
{
    return this->LoRaNbTrans;
}

void LoRaOptions::setLoRaNbTrans(int LoRaNbTrans)
{
    this->LoRaNbTrans = LoRaNbTrans;
}

class LoRaOptionsDescriptor : public omnetpp::cClassDescriptor
{
  private:
    mutable const char **propertyNames;
    enum FieldConstants {
        FIELD_LoRaTP,
        FIELD_LoRaCF,
        FIELD_LoRaSF,
        FIELD_LoRaBW,
        FIELD_LoRaCR,
        FIELD_UseHeader,
        FIELD_ADRACKReq,
        FIELD_LoRaNbTrans,
    };
  public:
    LoRaOptionsDescriptor();
    virtual ~LoRaOptionsDescriptor();

    virtual bool doesSupport(omnetpp::cObject *obj) const override;
    virtual const char **getPropertyNames() const override;
    virtual const char *getProperty(const char *propertyName) const override;
    virtual int getFieldCount() const override;
    virtual const char *getFieldName(int field) const override;
    virtual int findField(const char *fieldName) const override;
    virtual unsigned int getFieldTypeFlags(int field) const override;
    virtual const char *getFieldTypeString(int field) const override;
    virtual const char **getFieldPropertyNames(int field) const override;
    virtual const char *getFieldProperty(int field, const char *propertyName) const override;
    virtual int getFieldArraySize(omnetpp::any_ptr object, int field) const override;
    virtual void setFieldArraySize(omnetpp::any_ptr object, int field, int size) const override;

    virtual const char *getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const override;
    virtual std::string getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const override;
    virtual omnetpp::cValue getFieldValue(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const override;

    virtual const char *getFieldStructName(int field) const override;
    virtual omnetpp::any_ptr getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const override;
};

Register_ClassDescriptor(LoRaOptionsDescriptor)

LoRaOptionsDescriptor::LoRaOptionsDescriptor() : omnetpp::cClassDescriptor(omnetpp::opp_typename(typeid(flora::LoRaOptions)), "")
{
    propertyNames = nullptr;
}

LoRaOptionsDescriptor::~LoRaOptionsDescriptor()
{
    delete[] propertyNames;
}

bool LoRaOptionsDescriptor::doesSupport(omnetpp::cObject *obj) const
{
    return dynamic_cast<LoRaOptions *>(obj)!=nullptr;
}

const char **LoRaOptionsDescriptor::getPropertyNames() const
{
    if (!propertyNames) {
        static const char *names[] = {  nullptr };
        omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
        const char **baseNames = base ? base->getPropertyNames() : nullptr;
        propertyNames = mergeLists(baseNames, names);
    }
    return propertyNames;
}

const char *LoRaOptionsDescriptor::getProperty(const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? base->getProperty(propertyName) : nullptr;
}

int LoRaOptionsDescriptor::getFieldCount() const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? 8+base->getFieldCount() : 8;
}

unsigned int LoRaOptionsDescriptor::getFieldTypeFlags(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeFlags(field);
        field -= base->getFieldCount();
    }
    static unsigned int fieldTypeFlags[] = {
        FD_ISEDITABLE,    // FIELD_LoRaTP
        FD_ISEDITABLE,    // FIELD_LoRaCF
        FD_ISEDITABLE,    // FIELD_LoRaSF
        FD_ISEDITABLE,    // FIELD_LoRaBW
        FD_ISEDITABLE,    // FIELD_LoRaCR
        FD_ISEDITABLE,    // FIELD_UseHeader
        FD_ISEDITABLE,    // FIELD_ADRACKReq
        FD_ISEDITABLE,    // FIELD_LoRaNbTrans
    };
    return (field >= 0 && field < 8) ? fieldTypeFlags[field] : 0;
}

const char *LoRaOptionsDescriptor::getFieldName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldName(field);
        field -= base->getFieldCount();
    }
    static const char *fieldNames[] = {
        "LoRaTP",
        "LoRaCF",
        "LoRaSF",
        "LoRaBW",
        "LoRaCR",
        "UseHeader",
        "ADRACKReq",
        "LoRaNbTrans",
    };
    return (field >= 0 && field < 8) ? fieldNames[field] : nullptr;
}

int LoRaOptionsDescriptor::findField(const char *fieldName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    int baseIndex = base ? base->getFieldCount() : 0;
    if (strcmp(fieldName, "LoRaTP") == 0) return baseIndex + 0;
    if (strcmp(fieldName, "LoRaCF") == 0) return baseIndex + 1;
    if (strcmp(fieldName, "LoRaSF") == 0) return baseIndex + 2;
    if (strcmp(fieldName, "LoRaBW") == 0) return baseIndex + 3;
    if (strcmp(fieldName, "LoRaCR") == 0) return baseIndex + 4;
    if (strcmp(fieldName, "UseHeader") == 0) return baseIndex + 5;
    if (strcmp(fieldName, "ADRACKReq") == 0) return baseIndex + 6;
    if (strcmp(fieldName, "LoRaNbTrans") == 0) return baseIndex + 7;
    return base ? base->findField(fieldName) : -1;
}

const char *LoRaOptionsDescriptor::getFieldTypeString(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeString(field);
        field -= base->getFieldCount();
    }
    static const char *fieldTypeStrings[] = {
        "double",    // FIELD_LoRaTP
        "double",    // FIELD_LoRaCF
        "int",    // FIELD_LoRaSF
        "double",    // FIELD_LoRaBW
        "int",    // FIELD_LoRaCR
        "bool",    // FIELD_UseHeader
        "bool",    // FIELD_ADRACKReq
        "int",    // FIELD_LoRaNbTrans
    };
    return (field >= 0 && field < 8) ? fieldTypeStrings[field] : nullptr;
}

const char **LoRaOptionsDescriptor::getFieldPropertyNames(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldPropertyNames(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

const char *LoRaOptionsDescriptor::getFieldProperty(int field, const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldProperty(field, propertyName);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

int LoRaOptionsDescriptor::getFieldArraySize(omnetpp::any_ptr object, int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldArraySize(object, field);
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        default: return 0;
    }
}

void LoRaOptionsDescriptor::setFieldArraySize(omnetpp::any_ptr object, int field, int size) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldArraySize(object, field, size);
            return;
        }
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set array size of field %d of class 'LoRaOptions'", field);
    }
}

const char *LoRaOptionsDescriptor::getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldDynamicTypeString(object,field,i);
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        default: return nullptr;
    }
}

std::string LoRaOptionsDescriptor::getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValueAsString(object,field,i);
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        case FIELD_LoRaTP: return double2string(pp->getLoRaTP());
        case FIELD_LoRaCF: return double2string(pp->getLoRaCF());
        case FIELD_LoRaSF: return long2string(pp->getLoRaSF());
        case FIELD_LoRaBW: return double2string(pp->getLoRaBW());
        case FIELD_LoRaCR: return long2string(pp->getLoRaCR());
        case FIELD_UseHeader: return bool2string(pp->getUseHeader());
        case FIELD_ADRACKReq: return bool2string(pp->getADRACKReq());
        case FIELD_LoRaNbTrans: return long2string(pp->getLoRaNbTrans());
        default: return "";
    }
}

void LoRaOptionsDescriptor::setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValueAsString(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        case FIELD_LoRaTP: pp->setLoRaTP(string2double(value)); break;
        case FIELD_LoRaCF: pp->setLoRaCF(string2double(value)); break;
        case FIELD_LoRaSF: pp->setLoRaSF(string2long(value)); break;
        case FIELD_LoRaBW: pp->setLoRaBW(string2double(value)); break;
        case FIELD_LoRaCR: pp->setLoRaCR(string2long(value)); break;
        case FIELD_UseHeader: pp->setUseHeader(string2bool(value)); break;
        case FIELD_ADRACKReq: pp->setADRACKReq(string2bool(value)); break;
        case FIELD_LoRaNbTrans: pp->setLoRaNbTrans(string2long(value)); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'LoRaOptions'", field);
    }
}

omnetpp::cValue LoRaOptionsDescriptor::getFieldValue(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValue(object,field,i);
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        case FIELD_LoRaTP: return pp->getLoRaTP();
        case FIELD_LoRaCF: return pp->getLoRaCF();
        case FIELD_LoRaSF: return pp->getLoRaSF();
        case FIELD_LoRaBW: return pp->getLoRaBW();
        case FIELD_LoRaCR: return pp->getLoRaCR();
        case FIELD_UseHeader: return pp->getUseHeader();
        case FIELD_ADRACKReq: return pp->getADRACKReq();
        case FIELD_LoRaNbTrans: return pp->getLoRaNbTrans();
        default: throw omnetpp::cRuntimeError("Cannot return field %d of class 'LoRaOptions' as cValue -- field index out of range?", field);
    }
}

void LoRaOptionsDescriptor::setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValue(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        case FIELD_LoRaTP: pp->setLoRaTP(value.doubleValue()); break;
        case FIELD_LoRaCF: pp->setLoRaCF(value.doubleValue()); break;
        case FIELD_LoRaSF: pp->setLoRaSF(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_LoRaBW: pp->setLoRaBW(value.doubleValue()); break;
        case FIELD_LoRaCR: pp->setLoRaCR(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_UseHeader: pp->setUseHeader(value.boolValue()); break;
        case FIELD_ADRACKReq: pp->setADRACKReq(value.boolValue()); break;
        case FIELD_LoRaNbTrans: pp->setLoRaNbTrans(omnetpp::checked_int_cast<int>(value.intValue())); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'LoRaOptions'", field);
    }
}

const char *LoRaOptionsDescriptor::getFieldStructName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructName(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    };
}

omnetpp::any_ptr LoRaOptionsDescriptor::getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructValuePointer(object, field, i);
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        default: return omnetpp::any_ptr(nullptr);
    }
}

void LoRaOptionsDescriptor::setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldStructValuePointer(object, field, i, ptr);
            return;
        }
        field -= base->getFieldCount();
    }
    LoRaOptions *pp = omnetpp::fromAnyPtr<LoRaOptions>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'LoRaOptions'", field);
    }
}

Register_Class(LoRaAppPacket)

LoRaAppPacket::LoRaAppPacket() : ::inet::FieldsChunk()
{
}

LoRaAppPacket::LoRaAppPacket(const LoRaAppPacket& other) : ::inet::FieldsChunk(other)
{
    copy(other);
}

LoRaAppPacket::~LoRaAppPacket()
{
    delete [] this->fecPayload;
}

LoRaAppPacket& LoRaAppPacket::operator=(const LoRaAppPacket& other)
{
    if (this == &other) return *this;
    ::inet::FieldsChunk::operator=(other);
    copy(other);
    return *this;
}

void LoRaAppPacket::copy(const LoRaAppPacket& other)
{
    this->msgType = other.msgType;
    this->sampleMeasurement = other.sampleMeasurement;
    this->options = other.options;
    this->fecType = other.fecType;
    this->fecBaseFcnt = other.fecBaseFcnt;
    this->fecWindowSize = other.fecWindowSize;
    this->fecCoefBitmap = other.fecCoefBitmap;
    delete [] this->fecPayload;
    this->fecPayload = (other.fecPayload_arraysize==0) ? nullptr : new uint8_t[other.fecPayload_arraysize];
    fecPayload_arraysize = other.fecPayload_arraysize;
    for (size_t i = 0; i < fecPayload_arraysize; i++) {
        this->fecPayload[i] = other.fecPayload[i];
    }
}

void LoRaAppPacket::parsimPack(omnetpp::cCommBuffer *b) const
{
    ::inet::FieldsChunk::parsimPack(b);
    doParsimPacking(b,this->msgType);
    doParsimPacking(b,this->sampleMeasurement);
    doParsimPacking(b,this->options);
    doParsimPacking(b,this->fecType);
    doParsimPacking(b,this->fecBaseFcnt);
    doParsimPacking(b,this->fecWindowSize);
    doParsimPacking(b,this->fecCoefBitmap);
    b->pack(fecPayload_arraysize);
    doParsimArrayPacking(b,this->fecPayload,fecPayload_arraysize);
}

void LoRaAppPacket::parsimUnpack(omnetpp::cCommBuffer *b)
{
    ::inet::FieldsChunk::parsimUnpack(b);
    doParsimUnpacking(b,this->msgType);
    doParsimUnpacking(b,this->sampleMeasurement);
    doParsimUnpacking(b,this->options);
    doParsimUnpacking(b,this->fecType);
    doParsimUnpacking(b,this->fecBaseFcnt);
    doParsimUnpacking(b,this->fecWindowSize);
    doParsimUnpacking(b,this->fecCoefBitmap);
    delete [] this->fecPayload;
    b->unpack(fecPayload_arraysize);
    if (fecPayload_arraysize == 0) {
        this->fecPayload = nullptr;
    } else {
        this->fecPayload = new uint8_t[fecPayload_arraysize];
        doParsimArrayUnpacking(b,this->fecPayload,fecPayload_arraysize);
    }
}

int LoRaAppPacket::getMsgType() const
{
    return this->msgType;
}

void LoRaAppPacket::setMsgType(int msgType)
{
    handleChange();
    this->msgType = msgType;
}

int LoRaAppPacket::getSampleMeasurement() const
{
    return this->sampleMeasurement;
}

void LoRaAppPacket::setSampleMeasurement(int sampleMeasurement)
{
    handleChange();
    this->sampleMeasurement = sampleMeasurement;
}

const LoRaOptions& LoRaAppPacket::getOptions() const
{
    return this->options;
}

void LoRaAppPacket::setOptions(const LoRaOptions& options)
{
    handleChange();
    this->options = options;
}

int LoRaAppPacket::getFecType() const
{
    return this->fecType;
}

void LoRaAppPacket::setFecType(int fecType)
{
    handleChange();
    this->fecType = fecType;
}

uint16_t LoRaAppPacket::getFecBaseFcnt() const
{
    return this->fecBaseFcnt;
}

void LoRaAppPacket::setFecBaseFcnt(uint16_t fecBaseFcnt)
{
    handleChange();
    this->fecBaseFcnt = fecBaseFcnt;
}

int LoRaAppPacket::getFecWindowSize() const
{
    return this->fecWindowSize;
}

void LoRaAppPacket::setFecWindowSize(int fecWindowSize)
{
    handleChange();
    this->fecWindowSize = fecWindowSize;
}

uint32_t LoRaAppPacket::getFecCoefBitmap() const
{
    return this->fecCoefBitmap;
}

void LoRaAppPacket::setFecCoefBitmap(uint32_t fecCoefBitmap)
{
    handleChange();
    this->fecCoefBitmap = fecCoefBitmap;
}

size_t LoRaAppPacket::getFecPayloadArraySize() const
{
    return fecPayload_arraysize;
}

uint8_t LoRaAppPacket::getFecPayload(size_t k) const
{
    if (k >= fecPayload_arraysize) throw omnetpp::cRuntimeError("Array of size %lu indexed by %lu", (unsigned long)fecPayload_arraysize, (unsigned long)k);
    return this->fecPayload[k];
}

void LoRaAppPacket::setFecPayloadArraySize(size_t newSize)
{
    handleChange();
    uint8_t *fecPayload2 = (newSize==0) ? nullptr : new uint8_t[newSize];
    size_t minSize = fecPayload_arraysize < newSize ? fecPayload_arraysize : newSize;
    for (size_t i = 0; i < minSize; i++)
        fecPayload2[i] = this->fecPayload[i];
    for (size_t i = minSize; i < newSize; i++)
        fecPayload2[i] = 0;
    delete [] this->fecPayload;
    this->fecPayload = fecPayload2;
    fecPayload_arraysize = newSize;
}

void LoRaAppPacket::setFecPayload(size_t k, uint8_t fecPayload)
{
    if (k >= fecPayload_arraysize) throw omnetpp::cRuntimeError("Array of size %lu indexed by %lu", (unsigned long)fecPayload_arraysize, (unsigned long)k);
    handleChange();
    this->fecPayload[k] = fecPayload;
}

void LoRaAppPacket::insertFecPayload(size_t k, uint8_t fecPayload)
{
    if (k > fecPayload_arraysize) throw omnetpp::cRuntimeError("Array of size %lu indexed by %lu", (unsigned long)fecPayload_arraysize, (unsigned long)k);
    handleChange();
    size_t newSize = fecPayload_arraysize + 1;
    uint8_t *fecPayload2 = new uint8_t[newSize];
    size_t i;
    for (i = 0; i < k; i++)
        fecPayload2[i] = this->fecPayload[i];
    fecPayload2[k] = fecPayload;
    for (i = k + 1; i < newSize; i++)
        fecPayload2[i] = this->fecPayload[i-1];
    delete [] this->fecPayload;
    this->fecPayload = fecPayload2;
    fecPayload_arraysize = newSize;
}

void LoRaAppPacket::appendFecPayload(uint8_t fecPayload)
{
    insertFecPayload(fecPayload_arraysize, fecPayload);
}

void LoRaAppPacket::eraseFecPayload(size_t k)
{
    if (k >= fecPayload_arraysize) throw omnetpp::cRuntimeError("Array of size %lu indexed by %lu", (unsigned long)fecPayload_arraysize, (unsigned long)k);
    handleChange();
    size_t newSize = fecPayload_arraysize - 1;
    uint8_t *fecPayload2 = (newSize == 0) ? nullptr : new uint8_t[newSize];
    size_t i;
    for (i = 0; i < k; i++)
        fecPayload2[i] = this->fecPayload[i];
    for (i = k; i < newSize; i++)
        fecPayload2[i] = this->fecPayload[i+1];
    delete [] this->fecPayload;
    this->fecPayload = fecPayload2;
    fecPayload_arraysize = newSize;
}

class LoRaAppPacketDescriptor : public omnetpp::cClassDescriptor
{
  private:
    mutable const char **propertyNames;
    enum FieldConstants {
        FIELD_msgType,
        FIELD_sampleMeasurement,
        FIELD_options,
        FIELD_fecType,
        FIELD_fecBaseFcnt,
        FIELD_fecWindowSize,
        FIELD_fecCoefBitmap,
        FIELD_fecPayload,
    };
  public:
    LoRaAppPacketDescriptor();
    virtual ~LoRaAppPacketDescriptor();

    virtual bool doesSupport(omnetpp::cObject *obj) const override;
    virtual const char **getPropertyNames() const override;
    virtual const char *getProperty(const char *propertyName) const override;
    virtual int getFieldCount() const override;
    virtual const char *getFieldName(int field) const override;
    virtual int findField(const char *fieldName) const override;
    virtual unsigned int getFieldTypeFlags(int field) const override;
    virtual const char *getFieldTypeString(int field) const override;
    virtual const char **getFieldPropertyNames(int field) const override;
    virtual const char *getFieldProperty(int field, const char *propertyName) const override;
    virtual int getFieldArraySize(omnetpp::any_ptr object, int field) const override;
    virtual void setFieldArraySize(omnetpp::any_ptr object, int field, int size) const override;

    virtual const char *getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const override;
    virtual std::string getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const override;
    virtual omnetpp::cValue getFieldValue(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const override;

    virtual const char *getFieldStructName(int field) const override;
    virtual omnetpp::any_ptr getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const override;
};

Register_ClassDescriptor(LoRaAppPacketDescriptor)

LoRaAppPacketDescriptor::LoRaAppPacketDescriptor() : omnetpp::cClassDescriptor(omnetpp::opp_typename(typeid(flora::LoRaAppPacket)), "inet::FieldsChunk")
{
    propertyNames = nullptr;
}

LoRaAppPacketDescriptor::~LoRaAppPacketDescriptor()
{
    delete[] propertyNames;
}

bool LoRaAppPacketDescriptor::doesSupport(omnetpp::cObject *obj) const
{
    return dynamic_cast<LoRaAppPacket *>(obj)!=nullptr;
}

const char **LoRaAppPacketDescriptor::getPropertyNames() const
{
    if (!propertyNames) {
        static const char *names[] = {  nullptr };
        omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
        const char **baseNames = base ? base->getPropertyNames() : nullptr;
        propertyNames = mergeLists(baseNames, names);
    }
    return propertyNames;
}

const char *LoRaAppPacketDescriptor::getProperty(const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? base->getProperty(propertyName) : nullptr;
}

int LoRaAppPacketDescriptor::getFieldCount() const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? 8+base->getFieldCount() : 8;
}

unsigned int LoRaAppPacketDescriptor::getFieldTypeFlags(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeFlags(field);
        field -= base->getFieldCount();
    }
    static unsigned int fieldTypeFlags[] = {
        FD_ISEDITABLE,    // FIELD_msgType
        FD_ISEDITABLE,    // FIELD_sampleMeasurement
        FD_ISCOMPOUND,    // FIELD_options
        FD_ISEDITABLE,    // FIELD_fecType
        FD_ISEDITABLE,    // FIELD_fecBaseFcnt
        FD_ISEDITABLE,    // FIELD_fecWindowSize
        FD_ISEDITABLE,    // FIELD_fecCoefBitmap
        FD_ISARRAY | FD_ISEDITABLE | FD_ISRESIZABLE,    // FIELD_fecPayload
    };
    return (field >= 0 && field < 8) ? fieldTypeFlags[field] : 0;
}

const char *LoRaAppPacketDescriptor::getFieldName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldName(field);
        field -= base->getFieldCount();
    }
    static const char *fieldNames[] = {
        "msgType",
        "sampleMeasurement",
        "options",
        "fecType",
        "fecBaseFcnt",
        "fecWindowSize",
        "fecCoefBitmap",
        "fecPayload",
    };
    return (field >= 0 && field < 8) ? fieldNames[field] : nullptr;
}

int LoRaAppPacketDescriptor::findField(const char *fieldName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    int baseIndex = base ? base->getFieldCount() : 0;
    if (strcmp(fieldName, "msgType") == 0) return baseIndex + 0;
    if (strcmp(fieldName, "sampleMeasurement") == 0) return baseIndex + 1;
    if (strcmp(fieldName, "options") == 0) return baseIndex + 2;
    if (strcmp(fieldName, "fecType") == 0) return baseIndex + 3;
    if (strcmp(fieldName, "fecBaseFcnt") == 0) return baseIndex + 4;
    if (strcmp(fieldName, "fecWindowSize") == 0) return baseIndex + 5;
    if (strcmp(fieldName, "fecCoefBitmap") == 0) return baseIndex + 6;
    if (strcmp(fieldName, "fecPayload") == 0) return baseIndex + 7;
    return base ? base->findField(fieldName) : -1;
}

const char *LoRaAppPacketDescriptor::getFieldTypeString(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeString(field);
        field -= base->getFieldCount();
    }
    static const char *fieldTypeStrings[] = {
        "int",    // FIELD_msgType
        "int",    // FIELD_sampleMeasurement
        "flora::LoRaOptions",    // FIELD_options
        "int",    // FIELD_fecType
        "uint16_t",    // FIELD_fecBaseFcnt
        "int",    // FIELD_fecWindowSize
        "uint32_t",    // FIELD_fecCoefBitmap
        "uint8_t",    // FIELD_fecPayload
    };
    return (field >= 0 && field < 8) ? fieldTypeStrings[field] : nullptr;
}

const char **LoRaAppPacketDescriptor::getFieldPropertyNames(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldPropertyNames(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        case FIELD_msgType: {
            static const char *names[] = { "enum", "enum",  nullptr };
            return names;
        }
        default: return nullptr;
    }
}

const char *LoRaAppPacketDescriptor::getFieldProperty(int field, const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldProperty(field, propertyName);
        field -= base->getFieldCount();
    }
    switch (field) {
        case FIELD_msgType:
            if (!strcmp(propertyName, "enum")) return "AppPacketType";
            if (!strcmp(propertyName, "enum")) return "flora::AppPacketType";
            return nullptr;
        default: return nullptr;
    }
}

int LoRaAppPacketDescriptor::getFieldArraySize(omnetpp::any_ptr object, int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldArraySize(object, field);
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        case FIELD_fecPayload: return pp->getFecPayloadArraySize();
        default: return 0;
    }
}

void LoRaAppPacketDescriptor::setFieldArraySize(omnetpp::any_ptr object, int field, int size) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldArraySize(object, field, size);
            return;
        }
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        case FIELD_fecPayload: pp->setFecPayloadArraySize(size); break;
        default: throw omnetpp::cRuntimeError("Cannot set array size of field %d of class 'LoRaAppPacket'", field);
    }
}

const char *LoRaAppPacketDescriptor::getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldDynamicTypeString(object,field,i);
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        default: return nullptr;
    }
}

std::string LoRaAppPacketDescriptor::getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValueAsString(object,field,i);
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        case FIELD_msgType: return enum2string(pp->getMsgType(), "flora::AppPacketType");
        case FIELD_sampleMeasurement: return long2string(pp->getSampleMeasurement());
        case FIELD_options: return "";
        case FIELD_fecType: return long2string(pp->getFecType());
        case FIELD_fecBaseFcnt: return ulong2string(pp->getFecBaseFcnt());
        case FIELD_fecWindowSize: return long2string(pp->getFecWindowSize());
        case FIELD_fecCoefBitmap: return ulong2string(pp->getFecCoefBitmap());
        case FIELD_fecPayload: return ulong2string(pp->getFecPayload(i));
        default: return "";
    }
}

void LoRaAppPacketDescriptor::setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValueAsString(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        case FIELD_msgType: pp->setMsgType((flora::AppPacketType)string2enum(value, "flora::AppPacketType")); break;
        case FIELD_sampleMeasurement: pp->setSampleMeasurement(string2long(value)); break;
        case FIELD_fecType: pp->setFecType(string2long(value)); break;
        case FIELD_fecBaseFcnt: pp->setFecBaseFcnt(string2ulong(value)); break;
        case FIELD_fecWindowSize: pp->setFecWindowSize(string2long(value)); break;
        case FIELD_fecCoefBitmap: pp->setFecCoefBitmap(string2ulong(value)); break;
        case FIELD_fecPayload: pp->setFecPayload(i,string2ulong(value)); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'LoRaAppPacket'", field);
    }
}

omnetpp::cValue LoRaAppPacketDescriptor::getFieldValue(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValue(object,field,i);
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        case FIELD_msgType: return pp->getMsgType();
        case FIELD_sampleMeasurement: return pp->getSampleMeasurement();
        case FIELD_options: return omnetpp::toAnyPtr(&pp->getOptions()); break;
        case FIELD_fecType: return pp->getFecType();
        case FIELD_fecBaseFcnt: return (omnetpp::intval_t)(pp->getFecBaseFcnt());
        case FIELD_fecWindowSize: return pp->getFecWindowSize();
        case FIELD_fecCoefBitmap: return (omnetpp::intval_t)(pp->getFecCoefBitmap());
        case FIELD_fecPayload: return (omnetpp::intval_t)(pp->getFecPayload(i));
        default: throw omnetpp::cRuntimeError("Cannot return field %d of class 'LoRaAppPacket' as cValue -- field index out of range?", field);
    }
}

void LoRaAppPacketDescriptor::setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValue(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        case FIELD_msgType: pp->setMsgType((flora::AppPacketType)value.intValue()); break;
        case FIELD_sampleMeasurement: pp->setSampleMeasurement(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_fecType: pp->setFecType(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_fecBaseFcnt: pp->setFecBaseFcnt(omnetpp::checked_int_cast<uint16_t>(value.intValue())); break;
        case FIELD_fecWindowSize: pp->setFecWindowSize(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_fecCoefBitmap: pp->setFecCoefBitmap(omnetpp::checked_int_cast<uint32_t>(value.intValue())); break;
        case FIELD_fecPayload: pp->setFecPayload(i,omnetpp::checked_int_cast<uint8_t>(value.intValue())); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'LoRaAppPacket'", field);
    }
}

const char *LoRaAppPacketDescriptor::getFieldStructName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructName(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        case FIELD_options: return omnetpp::opp_typename(typeid(LoRaOptions));
        default: return nullptr;
    };
}

omnetpp::any_ptr LoRaAppPacketDescriptor::getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructValuePointer(object, field, i);
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        case FIELD_options: return omnetpp::toAnyPtr(&pp->getOptions()); break;
        default: return omnetpp::any_ptr(nullptr);
    }
}

void LoRaAppPacketDescriptor::setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldStructValuePointer(object, field, i, ptr);
            return;
        }
        field -= base->getFieldCount();
    }
    LoRaAppPacket *pp = omnetpp::fromAnyPtr<LoRaAppPacket>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'LoRaAppPacket'", field);
    }
}

}  // namespace flora

namespace omnetpp {

}  // namespace omnetpp

