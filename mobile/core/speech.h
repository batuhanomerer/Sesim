#pragma once
#include <string>
#include <vector>
#include <functional>
namespace tini {
using Progress=std::function<bool(int)>;
void validate(const std::string &path);
void speak(const std::string &models, const std::string &table,
           const std::vector<std::string> &takes, std::string text, bool english,
           float emphasis, float duration, const std::string &dest, Progress update);
}
