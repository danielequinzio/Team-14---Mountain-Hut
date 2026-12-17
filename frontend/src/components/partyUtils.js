// Helpers for the party of a hike (MH-23): the optional party size and the optional list
// of known members (name, surname and an optional phone number).

let nextMemberKey = 1;

// A new member row for the form. The key only identifies the row on screen.
export function newMember(values = {}) {
  const key = `member-${nextMemberKey}`;
  nextMemberKey += 1;
  return {
    key,
    name: values.name ?? "",
    surname: values.surname ?? "",
    phone: values.phone ?? "",
  };
}

export function emptyParty() {
  return { size: "", members: [] };
}

// The form values of a hike that already has a party (as sent by the backend).
export function partyFromHike(hike) {
  return {
    size: hike.party_size ? String(hike.party_size) : "",
    members: (hike.party_members || []).map((member) =>
      newMember({
        name: member.name,
        surname: member.surname,
        phone: member.phone_number || "",
      })
    ),
  };
}

function isBlankRow(member) {
  return !member.name.trim() && !member.surname.trim() && !member.phone.trim();
}

// Rows the user left completely empty are ignored.
function filledMembers(party) {
  return party.members.filter((member) => !isBlankRow(member));
}

// Returns a message for the first problem found, or "" when the party can be sent.
// The same rules as the backend, so the user sees the problem before sending.
export function validateParty(party) {
  const size = String(party.size).trim();
  if (size !== "" && !/^[1-9]\d*$/.test(size)) {
    return "The party size must be a whole number of at least 1.";
  }
  const members = filledMembers(party);
  if (members.some((member) => !member.name.trim() || !member.surname.trim())) {
    return "Each party member needs a name and a surname (the phone number is optional).";
  }
  if (size !== "" && members.length > Number(size)) {
    return `You listed ${members.length} members but the party size is ${size}. Increase the size or remove a member.`;
  }
  return "";
}

// The party as the backend wants it: no size and no members is allowed.
export function partyPayload(party) {
  const size = String(party.size).trim();
  return {
    party_size: size === "" ? null : Number(size),
    party_members: filledMembers(party).map((member) => ({
      name: member.name.trim(),
      surname: member.surname.trim(),
      phone_number: member.phone.trim() || null,
    })),
  };
}
