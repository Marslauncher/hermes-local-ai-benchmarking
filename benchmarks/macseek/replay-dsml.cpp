#include "tok/chat.hpp"

#include <iostream>
#include <iterator>
#include <string>

// Build with src/tok/chat.cpp and src/tok/json.cpp from the pinned MacSeek checkout.
// Pass one synthetic completion on stdin. Report only the call count and content presence.
int main() {
  const std::string input(std::istreambuf_iterator<char>(std::cin), {});
  const auto result = ms::chat::parse_reply(input, false);
  std::cout << result.tool_calls.size() << ' ' << (!result.content.empty()) << '\n';
}
